from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Alert,
    AlertStatus,
    Machine,
    StockItem,
    TelemetryStatus,
    WarehouseCode,
)
from app.schemas.alert import AlertRead
from app.services.event_bus import ensure_utc, event_bus
from app.services.inventory_service import get_warehouse_by_code, recalculate_machine_status


def _to_alert_read(alert: Alert) -> AlertRead:
    return AlertRead(
        id=alert.id,
        machine_id=alert.machine_id,
        machine_code=alert.machine.code,
        machine_name=alert.machine.name,
        part_id=alert.part_id,
        component_code=alert.part.component_code,
        part_name=alert.part.name,
        severity=alert.severity,
        status=alert.status,
        metric_value=alert.metric_value,
        occurrence_count=alert.occurrence_count,
        reserved_in_mine=alert.reserved_in_mine,
        sensor_timestamp=ensure_utc(alert.sensor_timestamp),
        last_seen_at=ensure_utc(alert.last_seen_at),
        resolved_at=(
            ensure_utc(alert.resolved_at) if alert.resolved_at is not None else None
        ),
        message=alert.message,
        created_at=ensure_utc(alert.created_at),
    )


def _load_alert_or_404(db: Session, alert_id: int) -> Alert:
    alert = db.scalar(
        select(Alert)
        .options(joinedload(Alert.machine), joinedload(Alert.part))
        .where(Alert.id == alert_id)
    )
    if alert is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Alerta {alert_id} no encontrada.",
        )
    return alert


def list_alerts(
    db: Session,
    status_filter: AlertStatus | None = None,
    severity: TelemetryStatus | None = None,
    machine_code: str | None = None,
) -> list[AlertRead]:
    stmt = (
        select(Alert)
        .join(Alert.machine)
        .options(joinedload(Alert.machine), joinedload(Alert.part))
        .order_by(Alert.last_seen_at.desc(), Alert.id.desc())
    )
    if status_filter is not None:
        stmt = stmt.where(Alert.status == status_filter)
    if severity is not None:
        stmt = stmt.where(Alert.severity == severity)
    if machine_code is not None:
        stmt = stmt.where(Machine.code == machine_code)

    alerts = list(db.scalars(stmt))
    return [_to_alert_read(alert) for alert in alerts]


def acknowledge_alert(db: Session, alert_id: int) -> AlertRead:
    alert = _load_alert_or_404(db, alert_id)
    if alert.status == AlertStatus.RESOLVED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"La alerta {alert_id} ya se encuentra resuelta.",
        )

    alert.status = AlertStatus.ACKNOWLEDGED
    db.commit()

    loaded = _load_alert_or_404(db, alert.id)
    event_bus.publish(
        "alert.updated",
        {
            "alert_id": loaded.id,
            "machine_code": loaded.machine.code,
            "status": loaded.status.value,
        },
    )
    return _to_alert_read(loaded)


def resolve_alert(db: Session, alert_id: int) -> AlertRead:
    """Resuelve la alerta, consume el repuesto en MINA y recalcula el estado del equipo."""
    alert = _load_alert_or_404(db, alert_id)
    if alert.status == AlertStatus.RESOLVED:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"La alerta {alert_id} ya se encuentra resuelta.",
        )

    mina = get_warehouse_by_code(db, WarehouseCode.MINA)
    mina_stock = db.scalar(
        select(StockItem).where(
            StockItem.warehouse_id == mina.id,
            StockItem.part_id == alert.part_id,
        )
    )

    stock_changed = False
    if alert.reserved_in_mine:
        if mina_stock is not None:
            mina_stock.quantity = max(0, mina_stock.quantity - 1)
            mina_stock.reserved_quantity = max(0, mina_stock.reserved_quantity - 1)
            stock_changed = True
        alert.reserved_in_mine = False
    elif (
        alert.severity == TelemetryStatus.REPLACE_NOW
        and mina_stock is not None
        and mina_stock.available_quantity >= 1
    ):
        mina_stock.quantity -= 1
        stock_changed = True

    alert.status = AlertStatus.RESOLVED
    alert.resolved_at = datetime.now(timezone.utc)
    recalculate_machine_status(db, alert.machine)
    db.commit()

    loaded = _load_alert_or_404(db, alert.id)
    event_bus.publish(
        "alert.updated",
        {
            "alert_id": loaded.id,
            "machine_code": loaded.machine.code,
            "status": loaded.status.value,
        },
    )
    if stock_changed:
        event_bus.publish(
            "stock.updated",
            {
                "warehouse_code": WarehouseCode.MINA.value,
                "component_code": loaded.part.component_code,
            },
        )
    return _to_alert_read(loaded)
