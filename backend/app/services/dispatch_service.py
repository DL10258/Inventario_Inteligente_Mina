from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    Alert,
    AlertStatus,
    DispatchOrder,
    DispatchOrderStatus,
    DispatchPriority,
    DispatchRequestSource,
    Machine,
    Part,
    StockItem,
    TelemetryStatus,
    WarehouseCode,
)
from app.schemas.dispatch import DispatchOrderRead, ManualDispatchCreate
from app.services.event_bus import ensure_utc, event_bus
from app.services.inventory_service import (
    create_dispatch_order_record,
    get_or_create_stock_item,
    get_warehouse_by_code,
)


def _to_dispatch_read(order: DispatchOrder) -> DispatchOrderRead:
    return DispatchOrderRead(
        id=order.id,
        order_code=order.order_code,
        origin_warehouse_code=order.origin_warehouse.code,
        destination_warehouse_code=order.destination_warehouse.code,
        part_id=order.part_id,
        component_code=order.part.component_code,
        part_name=order.part.name,
        alert_id=order.alert_id,
        target_machine_code=order.target_machine.code if order.target_machine else None,
        quantity=order.quantity,
        status=order.status,
        priority=order.priority,
        request_source=order.request_source,
        requested_by=order.requested_by,
        notes=order.notes,
        created_at=ensure_utc(order.created_at),
        dispatched_at=(
            ensure_utc(order.dispatched_at) if order.dispatched_at is not None else None
        ),
        delivered_at=(
            ensure_utc(order.delivered_at) if order.delivered_at is not None else None
        ),
    )


def _load_order_or_404(db: Session, order_id: int) -> DispatchOrder:
    order = db.scalar(
        select(DispatchOrder)
        .options(
            joinedload(DispatchOrder.origin_warehouse),
            joinedload(DispatchOrder.destination_warehouse),
            joinedload(DispatchOrder.part),
            joinedload(DispatchOrder.target_machine),
        )
        .where(DispatchOrder.id == order_id)
    )
    if order is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Orden de despacho {order_id} no encontrada.",
        )
    return order


def list_dispatches(
    db: Session,
    status_filter: DispatchOrderStatus | None = None,
    priority: DispatchPriority | None = None,
    request_source: DispatchRequestSource | None = None,
) -> list[DispatchOrderRead]:
    stmt = (
        select(DispatchOrder)
        .options(
            joinedload(DispatchOrder.origin_warehouse),
            joinedload(DispatchOrder.destination_warehouse),
            joinedload(DispatchOrder.part),
            joinedload(DispatchOrder.target_machine),
        )
        .order_by(DispatchOrder.created_at.desc(), DispatchOrder.id.desc())
    )
    if status_filter is not None:
        stmt = stmt.where(DispatchOrder.status == status_filter)
    if priority is not None:
        stmt = stmt.where(DispatchOrder.priority == priority)
    if request_source is not None:
        stmt = stmt.where(DispatchOrder.request_source == request_source)

    orders = list(db.scalars(stmt))
    return [_to_dispatch_read(order) for order in orders]


def create_manual_dispatch(
    db: Session,
    payload: ManualDispatchCreate,
) -> DispatchOrderRead:
    if payload.origin_warehouse_code == payload.destination_warehouse_code:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El almacén de origen y destino deben ser distintos.",
        )

    origin = get_warehouse_by_code(db, payload.origin_warehouse_code)
    destination = get_warehouse_by_code(db, payload.destination_warehouse_code)

    part = db.scalar(select(Part).where(Part.component_code == payload.component_code))
    if part is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Repuesto '{payload.component_code}' no encontrado.",
        )

    target_machine: Machine | None = None
    if payload.target_machine_code:
        target_machine = db.scalar(
            select(Machine).where(Machine.code == payload.target_machine_code)
        )
        if target_machine is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Máquina objetivo '{payload.target_machine_code}' no encontrada.",
            )

    origin_stock = db.scalar(
        select(StockItem).where(
            StockItem.warehouse_id == origin.id,
            StockItem.part_id == part.id,
        )
    )
    origin_available = origin_stock.available_quantity if origin_stock is not None else 0

    pending_outbound = (
        db.scalar(
            select(func.coalesce(func.sum(DispatchOrder.quantity), 0)).where(
                DispatchOrder.origin_warehouse_id == origin.id,
                DispatchOrder.part_id == part.id,
                DispatchOrder.status == DispatchOrderStatus.PENDING,
            )
        )
        or 0
    )

    effective_available = origin_available - pending_outbound
    if effective_available < payload.quantity:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Stock disponible insuficiente en {origin.code.value} para {part.component_code}: "
                f"disponible neto={max(0, effective_available)}, solicitado={payload.quantity}."
            ),
        )

    order = create_dispatch_order_record(
        db,
        origin_warehouse_id=origin.id,
        destination_warehouse_id=destination.id,
        part_id=part.id,
        quantity=payload.quantity,
        priority=payload.priority,
        request_source=DispatchRequestSource.MANUAL,
        requested_by=payload.requested_by,
        target_machine_id=target_machine.id if target_machine is not None else None,
        notes=payload.notes,
    )
    db.commit()

    loaded_order = _load_order_or_404(db, order.id)
    event_bus.publish(
        "dispatch.updated",
        {
            "order_code": loaded_order.order_code,
            "status": loaded_order.status.value,
            "request_source": loaded_order.request_source.value,
        },
    )
    return _to_dispatch_read(loaded_order)


def ship_dispatch_order(db: Session, order_id: int) -> DispatchOrderRead:
    """Marca salida física desde origen (PENDING -> IN_TRANSIT) descontando stock en origen."""
    order = _load_order_or_404(db, order_id)
    if order.status != DispatchOrderStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"La orden {order.order_code} no puede despacharse desde estado "
                f"{order.status.value}."
            ),
        )

    origin_stock = db.scalar(
        select(StockItem).where(
            StockItem.warehouse_id == order.origin_warehouse_id,
            StockItem.part_id == order.part_id,
        )
    )
    if origin_stock is None or origin_stock.available_quantity < order.quantity:
        available = origin_stock.available_quantity if origin_stock is not None else 0
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Stock físico insuficiente en {order.origin_warehouse.code.value} para despachar "
                f"{order.order_code}: disponible={available}, requerido={order.quantity}."
            ),
        )

    # Descuento inmediato en origen; en destino solo sube al confirmar entrega física.
    origin_stock.quantity -= order.quantity
    order.status = DispatchOrderStatus.IN_TRANSIT
    order.dispatched_at = datetime.now(timezone.utc)
    db.commit()

    loaded_order = _load_order_or_404(db, order.id)
    event_bus.publish(
        "dispatch.updated",
        {"order_code": loaded_order.order_code, "status": loaded_order.status.value},
    )
    event_bus.publish(
        "stock.updated",
        {
            "warehouse_code": loaded_order.origin_warehouse.code.value,
            "component_code": loaded_order.part.component_code,
        },
    )
    return _to_dispatch_read(loaded_order)


def deliver_dispatch_order(db: Session, order_id: int) -> DispatchOrderRead:
    """Confirma recepción física en destino (IN_TRANSIT -> DELIVERED) y auto-asigna reservas."""
    order = _load_order_or_404(db, order_id)
    if order.status != DispatchOrderStatus.IN_TRANSIT:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"La orden {order.order_code} debe estar IN_TRANSIT para confirmar entrega "
                f"(estado actual: {order.status.value})."
            ),
        )

    dest_stock = get_or_create_stock_item(db, order.destination_warehouse_id, order.part_id)
    dest_stock.quantity += order.quantity
    order.status = DispatchOrderStatus.DELIVERED
    order.delivered_at = datetime.now(timezone.utc)

    # Auto-asignar unidades recibidas en MINA a alertas críticas sin reserva previa
    if order.destination_warehouse.code == WarehouseCode.MINA:
        waiting_alerts = list(
            db.scalars(
                select(Alert)
                .where(
                    Alert.part_id == order.part_id,
                    Alert.severity == TelemetryStatus.REPLACE_NOW,
                    Alert.status.in_([AlertStatus.OPEN, AlertStatus.ACKNOWLEDGED]),
                    Alert.reserved_in_mine.is_(False),
                )
                .order_by(Alert.created_at.asc(), Alert.id.asc())
            )
        )
        for waiting_alert in waiting_alerts:
            if dest_stock.available_quantity < 1:
                break
            dest_stock.reserved_quantity += 1
            waiting_alert.reserved_in_mine = True

    db.commit()

    loaded_order = _load_order_or_404(db, order.id)
    event_bus.publish(
        "dispatch.updated",
        {"order_code": loaded_order.order_code, "status": loaded_order.status.value},
    )
    event_bus.publish(
        "stock.updated",
        {
            "warehouse_code": loaded_order.destination_warehouse.code.value,
            "component_code": loaded_order.part.component_code,
        },
    )
    return _to_dispatch_read(loaded_order)


def cancel_dispatch_order(db: Session, order_id: int) -> DispatchOrderRead:
    order = _load_order_or_404(db, order_id)
    if order.status != DispatchOrderStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Solo se pueden cancelar órdenes PENDING (estado actual: {order.status.value})."
            ),
        )

    order.status = DispatchOrderStatus.CANCELLED
    db.commit()

    loaded_order = _load_order_or_404(db, order.id)
    event_bus.publish(
        "dispatch.updated",
        {"order_code": loaded_order.order_code, "status": loaded_order.status.value},
    )
    return _to_dispatch_read(loaded_order)
