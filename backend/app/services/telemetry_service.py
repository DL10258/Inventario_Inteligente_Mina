from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Alert,
    AlertStatus,
    DispatchOrder,
    DispatchOrderStatus,
    DispatchPriority,
    DispatchRequestSource,
    Machine,
    MachineComponentState,
    Part,
    TelemetryAction,
    TelemetryStatus,
    WarehouseCode,
)
from app.schemas.telemetry import (
    TelemetryAckResponse,
    TelemetryBatchAckResponse,
    TelemetryBatchPayload,
    TelemetryPayload,
)
from app.services.event_bus import ensure_utc, event_bus
from app.services.inventory_service import (
    create_dispatch_order_record,
    get_inbound_quantities,
    get_or_create_stock_item,
    get_warehouse_by_code,
    recalculate_machine_status,
)


def _upsert_alert_from_telemetry(
    db: Session,
    *,
    machine: Machine,
    part: Part,
    status_signal: TelemetryStatus,
    metric_value: float,
    sensor_ts: datetime,
    now_utc: datetime,
) -> tuple[Alert, TelemetryAction]:
    """Crea, deduplica o escala una alerta activa sin duplicar incidencias abiertas."""
    active_alert = db.scalar(
        select(Alert).where(
            Alert.machine_id == machine.id,
            Alert.part_id == part.id,
            Alert.status.in_([AlertStatus.OPEN, AlertStatus.ACKNOWLEDGED]),
        )
    )

    if active_alert is not None:
        active_alert.occurrence_count += 1
        active_alert.metric_value = metric_value
        active_alert.sensor_timestamp = sensor_ts
        active_alert.last_seen_at = now_utc

        if (
            status_signal == TelemetryStatus.REPLACE_NOW
            and active_alert.severity == TelemetryStatus.WARNING
        ):
            active_alert.severity = TelemetryStatus.REPLACE_NOW
            active_alert.message = (
                f"Alerta escalada a REPLACE_NOW en {machine.code} ({part.component_code}): "
                f"métrica {metric_value}."
            )
            db.flush()
            return active_alert, TelemetryAction.ALERT_ESCALATED

        db.flush()
        return active_alert, TelemetryAction.ALERT_DEDUPLICATED

    msg_prefix = (
        "Reemplazo inmediato requerido"
        if status_signal == TelemetryStatus.REPLACE_NOW
        else "Desgaste preventivo detectado"
    )
    new_alert = Alert(
        machine_id=machine.id,
        part_id=part.id,
        severity=status_signal,
        status=AlertStatus.OPEN,
        metric_value=metric_value,
        occurrence_count=1,
        reserved_in_mine=False,
        sensor_timestamp=sensor_ts,
        last_seen_at=now_utc,
        message=f"{msg_prefix} en {machine.code} ({part.component_code}): métrica {metric_value}.",
    )
    db.add(new_alert)
    db.flush()
    return new_alert, TelemetryAction.ALERT_CREATED


def process_telemetry_signal(
    db: Session,
    payload: TelemetryPayload,
    commit: bool = True,
) -> TelemetryAckResponse:
    """Motor transaccional de telemetría: deduplicación, reserva y despacho predictivo."""
    sensor_ts = ensure_utc(payload.timestamp)
    now_utc = datetime.now(timezone.utc)

    machine = db.scalar(select(Machine).where(Machine.code == payload.machine_id))
    if machine is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Máquina '{payload.machine_id}' no registrada en el sistema.",
        )

    part = db.scalar(select(Part).where(Part.component_code == payload.component_code))
    if part is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Componente '{payload.component_code}' no registrado en el catálogo.",
        )

    mina = get_warehouse_by_code(db, WarehouseCode.MINA)
    lima = get_warehouse_by_code(db, WarehouseCode.LIMA)
    mina_stock = get_or_create_stock_item(db, mina.id, part.id)
    get_or_create_stock_item(db, lima.id, part.id)

    # Protección contra lecturas fuera de orden (retraso por cobertura en mina)
    component_state = db.scalar(
        select(MachineComponentState).where(
            MachineComponentState.machine_id == machine.id,
            MachineComponentState.part_id == part.id,
        )
    )
    if component_state is not None and sensor_ts < ensure_utc(component_state.last_sensor_timestamp):
        return TelemetryAckResponse(
            accepted=True,
            message="Lectura ignorada por timestamp anterior a la última señal procesada.",
            telemetry=payload,
            received_at=now_utc,
            action=TelemetryAction.IGNORED_STALE_TIMESTAMP,
            alert_id=None,
            dispatch_order_code=None,
            reserved_in_mine=False,
        )

    if component_state is None:
        component_state = MachineComponentState(
            machine_id=machine.id,
            part_id=part.id,
            last_status=payload.status,
            last_metric_value=payload.metric_value,
            last_sensor_timestamp=sensor_ts,
            updated_at=now_utc,
        )
        db.add(component_state)
    else:
        component_state.last_status = payload.status
        component_state.last_metric_value = payload.metric_value
        component_state.last_sensor_timestamp = sensor_ts
        component_state.updated_at = now_utc
    db.flush()

    if machine.last_telemetry_at is None or sensor_ts > ensure_utc(machine.last_telemetry_at):
        machine.last_telemetry_at = sensor_ts

    dispatch_order_code: str | None = None
    dispatch_changed = False
    alert: Alert | None = None

    if payload.status == TelemetryStatus.OK:
        recalculate_machine_status(db, machine)
        action = TelemetryAction.TELEMETRY_OK
        message = "Lectura nominal (OK) registrada correctamente."
        active_alert = db.scalar(
            select(Alert).where(
                Alert.machine_id == machine.id,
                Alert.part_id == part.id,
                Alert.status.in_([AlertStatus.OPEN, AlertStatus.ACKNOWLEDGED]),
            )
        )
        alert_id = active_alert.id if active_alert is not None else None
        reserved_in_mine = active_alert.reserved_in_mine if active_alert is not None else False
    else:
        alert, action = _upsert_alert_from_telemetry(
            db,
            machine=machine,
            part=part,
            status_signal=payload.status,
            metric_value=payload.metric_value,
            sensor_ts=sensor_ts,
            now_utc=now_utc,
        )

        if payload.status == TelemetryStatus.WARNING:
            pending_in, transit_in = get_inbound_quantities(db, mina.id, part.id)
            inbound_total = pending_in + transit_in
            if part.lead_time_hours > 0 and mina_stock.available_quantity == 0 and inbound_total == 0:
                predictive_priority = (
                    DispatchPriority.URGENT
                    if (part.lead_time_hours >= 36 and part.criticality.upper() == "CRITICAL")
                    else DispatchPriority.NORMAL
                )
                order = create_dispatch_order_record(
                    db,
                    origin_warehouse_id=lima.id,
                    destination_warehouse_id=mina.id,
                    part_id=part.id,
                    quantity=max(1, mina_stock.min_threshold),
                    priority=predictive_priority,
                    request_source=DispatchRequestSource.SENSOR_PREDICTIVE,
                    requested_by="Motor Predictivo",
                    alert_id=alert.id,
                    target_machine_id=machine.id,
                    notes=(
                        f"Despacho predictivo por WARNING en {machine.code} "
                        f"(stock disponible MINA=0, lead_time={part.lead_time_hours}h)"
                    ),
                )
                dispatch_order_code = order.order_code
                dispatch_changed = True
            message = "Señal preventiva (WARNING) procesada correctamente."
        else:
            # REPLACE_NOW: intentar reserva local en MINA o escalar/generar orden urgente en LIMA
            if not alert.reserved_in_mine and mina_stock.available_quantity >= 1:
                mina_stock.reserved_quantity += 1
                alert.reserved_in_mine = True
                pending_in, transit_in = get_inbound_quantities(db, mina.id, part.id)
                inbound_total = pending_in + transit_in
                deficit = mina_stock.min_threshold - (mina_stock.available_quantity + inbound_total)
                if deficit > 0:
                    order = create_dispatch_order_record(
                        db,
                        origin_warehouse_id=lima.id,
                        destination_warehouse_id=mina.id,
                        part_id=part.id,
                        quantity=deficit,
                        priority=DispatchPriority.NORMAL,
                        request_source=DispatchRequestSource.SENSOR_AUTO,
                        requested_by="Motor Predictivo",
                        alert_id=alert.id,
                        target_machine_id=machine.id,
                        notes=f"Reposición automática de stock mínimo tras reserva para {machine.code}",
                    )
                    dispatch_order_code = order.order_code
                    dispatch_changed = True
            elif not alert.reserved_in_mine and mina_stock.available_quantity == 0:
                pending_alert_order = db.scalar(
                    select(DispatchOrder).where(
                        DispatchOrder.alert_id == alert.id,
                        DispatchOrder.status == DispatchOrderStatus.PENDING,
                    )
                )
                if pending_alert_order is not None:
                    if pending_alert_order.priority == DispatchPriority.NORMAL:
                        pending_alert_order.priority = DispatchPriority.URGENT
                        dispatch_changed = True
                    dispatch_order_code = pending_alert_order.order_code

                unreserved_critical_count = (
                    db.scalar(
                        select(func.count(Alert.id)).where(
                            Alert.part_id == part.id,
                            Alert.severity == TelemetryStatus.REPLACE_NOW,
                            Alert.status.in_([AlertStatus.OPEN, AlertStatus.ACKNOWLEDGED]),
                            Alert.reserved_in_mine.is_(False),
                        )
                    )
                    or 0
                )
                pending_in, transit_in = get_inbound_quantities(db, mina.id, part.id)
                inbound_total = pending_in + transit_in
                if inbound_total < unreserved_critical_count:
                    needed_qty = max(
                        1,
                        (unreserved_critical_count + mina_stock.min_threshold) - inbound_total,
                    )
                    order = create_dispatch_order_record(
                        db,
                        origin_warehouse_id=lima.id,
                        destination_warehouse_id=mina.id,
                        part_id=part.id,
                        quantity=needed_qty,
                        priority=DispatchPriority.URGENT,
                        request_source=DispatchRequestSource.SENSOR_AUTO,
                        requested_by="Motor Predictivo",
                        alert_id=alert.id,
                        target_machine_id=machine.id,
                        notes=f"URGENTE: Quiebre de stock en MINA ante REPLACE_NOW en {machine.code}",
                    )
                    dispatch_order_code = order.order_code
                    dispatch_changed = True

            message = "Señal crítica (REPLACE_NOW) procesada correctamente."

        recalculate_machine_status(db, machine)
        alert_id = alert.id
        reserved_in_mine = alert.reserved_in_mine

    if not commit:
        db.flush()
    else:
        db.commit()
        event_bus.publish(
            "telemetry.processed",
            {
                "machine_id": machine.code,
                "component_code": part.component_code,
                "status": payload.status.value,
                "action": action.value,
            },
        )
        if alert is not None:
            event_bus.publish(
                "alert.updated",
                {
                    "alert_id": alert.id,
                    "machine_code": machine.code,
                    "severity": alert.severity.value,
                    "status": alert.status.value,
                },
            )
        if dispatch_changed and dispatch_order_code is not None:
            event_bus.publish(
                "dispatch.updated",
                {
                    "order_code": dispatch_order_code,
                    "component_code": part.component_code,
                },
            )

    return TelemetryAckResponse(
        accepted=True,
        message=message,
        telemetry=payload,
        received_at=now_utc,
        action=action,
        alert_id=alert_id,
        dispatch_order_code=dispatch_order_code,
        reserved_in_mine=reserved_in_mine,
    )


def process_telemetry_batch(
    db: Session,
    batch: TelemetryBatchPayload,
) -> TelemetryBatchAckResponse:
    """Procesa un lote de lecturas offline ordenándolas cronológicamente por sensor_timestamp."""
    ordered_readings = sorted(batch.readings, key=lambda item: ensure_utc(item.timestamp))
    results: list[TelemetryAckResponse] = []

    for reading in ordered_readings:
        results.append(process_telemetry_signal(db=db, payload=reading, commit=False))

    db.commit()

    ignored_stale_count = sum(
        1 for res in results if res.action == TelemetryAction.IGNORED_STALE_TIMESTAMP
    )
    processed_count = len(results) - ignored_stale_count

    event_bus.publish(
        "telemetry.batch_processed",
        {
            "total_received": len(results),
            "processed_count": processed_count,
            "ignored_stale_count": ignored_stale_count,
        },
    )

    return TelemetryBatchAckResponse(
        total_received=len(results),
        processed_count=processed_count,
        ignored_stale_count=ignored_stale_count,
        results=results,
    )
