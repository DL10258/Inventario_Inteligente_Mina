from datetime import datetime, timezone
from uuid import uuid4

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
    MachineStatus,
    Part,
    StockItem,
    TelemetryStatus,
    Warehouse,
    WarehouseCode,
)
from app.schemas.inventory import MachineRead, PartRead, StockItemRead
from app.services.event_bus import ensure_utc


def get_warehouse_by_code(db: Session, code: WarehouseCode) -> Warehouse:
    warehouse = db.scalar(select(Warehouse).where(Warehouse.code == code))
    if warehouse is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Almacén '{code.value}' no registrado.",
        )
    return warehouse


def get_or_create_stock_item(
    db: Session,
    warehouse_id: int,
    part_id: int,
    default_min_threshold: int = 1,
) -> StockItem:
    stock_item = db.scalar(
        select(StockItem).where(
            StockItem.warehouse_id == warehouse_id,
            StockItem.part_id == part_id,
        )
    )
    if stock_item is None:
        stock_item = StockItem(
            warehouse_id=warehouse_id,
            part_id=part_id,
            quantity=0,
            reserved_quantity=0,
            min_threshold=default_min_threshold,
        )
        db.add(stock_item)
        db.flush()
    return stock_item


def recalculate_machine_status(db: Session, machine: Machine) -> MachineStatus:
    """Recalcula el estado operativo de la máquina según sus alertas activas."""
    db.flush()
    active_severities = list(
        db.scalars(
            select(Alert.severity).where(
                Alert.machine_id == machine.id,
                Alert.status.in_([AlertStatus.OPEN, AlertStatus.ACKNOWLEDGED]),
            )
        )
    )
    if TelemetryStatus.REPLACE_NOW in active_severities:
        machine.status = MachineStatus.MAINTENANCE_REQUIRED
    elif TelemetryStatus.WARNING in active_severities:
        machine.status = MachineStatus.WARNING
    else:
        machine.status = MachineStatus.OPERATIONAL
    return machine.status


def get_inbound_quantities(
    db: Session,
    destination_warehouse_id: int,
    part_id: int,
) -> tuple[int, int]:
    """Retorna (pending_inbound, in_transit_inbound) hacia un almacén para un repuesto."""
    rows = db.execute(
        select(
            DispatchOrder.status,
            func.coalesce(func.sum(DispatchOrder.quantity), 0),
        )
        .where(
            DispatchOrder.destination_warehouse_id == destination_warehouse_id,
            DispatchOrder.part_id == part_id,
            DispatchOrder.status.in_(
                [DispatchOrderStatus.PENDING, DispatchOrderStatus.IN_TRANSIT]
            ),
        )
        .group_by(DispatchOrder.status)
    ).all()

    totals = {row_status: int(qty) for row_status, qty in rows}
    return (
        totals.get(DispatchOrderStatus.PENDING, 0),
        totals.get(DispatchOrderStatus.IN_TRANSIT, 0),
    )


def create_dispatch_order_record(
    db: Session,
    *,
    origin_warehouse_id: int,
    destination_warehouse_id: int,
    part_id: int,
    quantity: int,
    priority: DispatchPriority,
    request_source: DispatchRequestSource,
    requested_by: str | None = None,
    alert_id: int | None = None,
    target_machine_id: int | None = None,
    notes: str | None = None,
) -> DispatchOrder:
    """Inserta una orden de despacho generando un código correlativo único."""
    now_utc = datetime.now(timezone.utc)
    order = DispatchOrder(
        order_code=f"TMP-{uuid4().hex[:12]}",
        origin_warehouse_id=origin_warehouse_id,
        destination_warehouse_id=destination_warehouse_id,
        part_id=part_id,
        alert_id=alert_id,
        target_machine_id=target_machine_id,
        quantity=quantity,
        status=DispatchOrderStatus.PENDING,
        priority=priority,
        request_source=request_source,
        requested_by=requested_by,
        notes=notes,
        created_at=now_utc,
    )
    db.add(order)
    db.flush()
    order.order_code = f"DSP-{now_utc.year}-{order.id:04d}"
    return order


def list_machines(db: Session) -> list[MachineRead]:
    machines = list(db.scalars(select(Machine).order_by(Machine.code.asc())))
    counts_rows = db.execute(
        select(Alert.machine_id, func.count(Alert.id))
        .where(Alert.status.in_([AlertStatus.OPEN, AlertStatus.ACKNOWLEDGED]))
        .group_by(Alert.machine_id)
    ).all()
    counts_map = {machine_id: int(count) for machine_id, count in counts_rows}

    return [
        MachineRead(
            id=machine.id,
            code=machine.code,
            name=machine.name,
            model=machine.model,
            area=machine.area,
            status=machine.status,
            last_telemetry_at=(
                ensure_utc(machine.last_telemetry_at)
                if machine.last_telemetry_at is not None
                else None
            ),
            active_alerts_count=counts_map.get(machine.id, 0),
        )
        for machine in machines
    ]


def list_parts(db: Session) -> list[PartRead]:
    parts = list(db.scalars(select(Part).order_by(Part.component_code.asc())))
    return [PartRead.model_validate(part) for part in parts]


def list_inventory(
    db: Session,
    warehouse_code: WarehouseCode | None = None,
) -> list[StockItemRead]:
    stmt = (
        select(StockItem)
        .join(StockItem.warehouse)
        .join(StockItem.part)
        .options(joinedload(StockItem.warehouse), joinedload(StockItem.part))
        .order_by(Warehouse.code.asc(), Part.component_code.asc())
    )
    if warehouse_code is not None:
        stmt = stmt.where(Warehouse.code == warehouse_code)

    items = list(db.scalars(stmt))

    inbound_rows = db.execute(
        select(
            DispatchOrder.destination_warehouse_id,
            DispatchOrder.part_id,
            DispatchOrder.status,
            func.coalesce(func.sum(DispatchOrder.quantity), 0),
        )
        .where(
            DispatchOrder.status.in_(
                [DispatchOrderStatus.PENDING, DispatchOrderStatus.IN_TRANSIT]
            )
        )
        .group_by(
            DispatchOrder.destination_warehouse_id,
            DispatchOrder.part_id,
            DispatchOrder.status,
        )
    ).all()

    inbound_map: dict[tuple[int, int, DispatchOrderStatus], int] = {
        (dest_id, part_id, order_status): int(qty)
        for dest_id, part_id, order_status, qty in inbound_rows
    }

    return [
        StockItemRead(
            id=item.id,
            warehouse_code=item.warehouse.code,
            warehouse_name=item.warehouse.name,
            part_id=item.part_id,
            component_code=item.part.component_code,
            part_name=item.part.name,
            category=item.part.category,
            criticality=item.part.criticality,
            lead_time_hours=item.part.lead_time_hours,
            quantity=item.quantity,
            reserved_quantity=item.reserved_quantity,
            available_quantity=item.available_quantity,
            min_threshold=item.min_threshold,
            pending_inbound=inbound_map.get(
                (item.warehouse_id, item.part_id, DispatchOrderStatus.PENDING), 0
            ),
            in_transit_inbound=inbound_map.get(
                (item.warehouse_id, item.part_id, DispatchOrderStatus.IN_TRANSIT), 0
            ),
            updated_at=ensure_utc(item.updated_at),
        )
        for item in items
    ]
