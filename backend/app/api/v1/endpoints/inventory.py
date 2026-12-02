from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import WarehouseCode
from app.schemas.inventory import MachineRead, PartRead, StockItemRead
from app.services.inventory_service import list_inventory, list_machines, list_parts

router = APIRouter(tags=["Inventory & Fleet"])


@router.get(
    "/machines",
    response_model=list[MachineRead],
    summary="Listar estado operativo de equipos en Unidad Minera",
)
def get_machines(db: Session = Depends(get_db)) -> list[MachineRead]:
    return list_machines(db)


@router.get(
    "/parts",
    response_model=list[PartRead],
    summary="Listar catálogo maestro de repuestos críticos",
)
def get_parts(db: Session = Depends(get_db)) -> list[PartRead]:
    return list_parts(db)


@router.get(
    "/inventory",
    response_model=list[StockItemRead],
    summary="Consultar existencias por almacén incluyendo stock reservado y en tránsito",
)
def get_inventory(
    warehouse: WarehouseCode | None = Query(
        default=None,
        description="Filtrar por código de almacén (MINA o LIMA).",
    ),
    db: Session = Depends(get_db),
) -> list[StockItemRead]:
    return list_inventory(db, warehouse_code=warehouse)
