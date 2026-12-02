"""Script idempotente para poblar datos base de prueba en desarrollo local.

Ejecución desde el directorio `backend/`:
    python -m app.db.seed
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import (
    Machine,
    MachineStatus,
    Part,
    StockItem,
    Warehouse,
    WarehouseCode,
)


def seed_database(db: Session) -> None:
    # 1. Almacenes base: MINA y LIMA
    warehouses_seed = [
        {
            "code": WarehouseCode.MINA,
            "name": "Almacén Unidad Minera Sur",
            "location": "Campamento Minero Operativo - 4,100 msnm",
        },
        {
            "code": WarehouseCode.LIMA,
            "name": "Almacén Central Lima",
            "location": "Centro Logístico Callao - Lima",
        },
    ]

    warehouses_by_code: dict[WarehouseCode, Warehouse] = {}
    for item in warehouses_seed:
        warehouse = db.scalar(select(Warehouse).where(Warehouse.code == item["code"]))
        if warehouse is None:
            warehouse = Warehouse(**item)
            db.add(warehouse)
            db.flush()
        warehouses_by_code[item["code"]] = warehouse

    mina_warehouse = warehouses_by_code[WarehouseCode.MINA]
    lima_warehouse = warehouses_by_code[WarehouseCode.LIMA]

    # 2. Tres máquinas operativas en la Unidad Minera
    machines_seed = [
        {
            "code": "CAT-797F-01",
            "name": "Camión de Acarreo Caterpillar 797F #01",
            "model": "Caterpillar 797F",
            "area": "Tajo Abierto Norte",
            "status": MachineStatus.OPERATIONAL,
            "warehouse_id": mina_warehouse.id,
        },
        {
            "code": "KOM-980E-02",
            "name": "Camión Eléctrico Komatsu 980E-5 #02",
            "model": "Komatsu 980E-5",
            "area": "Rampa Principal Sur",
            "status": MachineStatus.WARNING,
            "warehouse_id": mina_warehouse.id,
        },
        {
            "code": "EPI-282-03",
            "name": "Jumbo de Perforación Epiroc Boomer 282 #03",
            "model": "Epiroc Boomer 282",
            "area": "Galería Subterránea Nivel 420",
            "status": MachineStatus.OPERATIONAL,
            "warehouse_id": mina_warehouse.id,
        },
    ]

    for item in machines_seed:
        existing_machine = db.scalar(select(Machine).where(Machine.code == item["code"]))
        if existing_machine is None:
            db.add(Machine(**item))

    # 3. Catálogo de repuestos críticos monitoreados por chips/sensores
    parts_seed = [
        {
            "component_code": "HYD-PUMP-900",
            "name": "Bomba Hidráulica Principal de Alta Presión",
            "category": "Hidráulica",
            "unit": "UND",
            "criticality": "CRITICAL",
            "lead_time_hours": 36,
        },
        {
            "component_code": "BRK-DISC-450",
            "name": "Disco de Freno Húmedo Reforzado",
            "category": "Sistema de Frenos",
            "unit": "UND",
            "criticality": "HIGH",
            "lead_time_hours": 48,
        },
        {
            "component_code": "DRL-BIT-120",
            "name": "Broca de Perforación Carburo Tungsteno 45mm",
            "category": "Perforación",
            "unit": "UND",
            "criticality": "HIGH",
            "lead_time_hours": 24,
        },
        {
            "component_code": "TRB-CORE-700",
            "name": "Núcleo de Turbocompresor Diésel",
            "category": "Motorización",
            "unit": "UND",
            "criticality": "CRITICAL",
            "lead_time_hours": 48,
        },
    ]

    parts_by_code: dict[str, Part] = {}
    for item in parts_seed:
        part = db.scalar(select(Part).where(Part.component_code == item["component_code"]))
        if part is None:
            part = Part(**item)
            db.add(part)
            db.flush()
        parts_by_code[item["component_code"]] = part

    # 4. Stock inicial en MINA y LIMA
    stock_seed = [
        # Stock en MINA (incluye caso sin stock local para probar reposición desde LIMA)
        (mina_warehouse.id, parts_by_code["HYD-PUMP-900"].id, 1, 1),
        (mina_warehouse.id, parts_by_code["BRK-DISC-450"].id, 2, 2),
        (mina_warehouse.id, parts_by_code["DRL-BIT-120"].id, 0, 2),
        (mina_warehouse.id, parts_by_code["TRB-CORE-700"].id, 1, 1),
        # Stock en Almacén Central LIMA
        (lima_warehouse.id, parts_by_code["HYD-PUMP-900"].id, 6, 2),
        (lima_warehouse.id, parts_by_code["BRK-DISC-450"].id, 14, 4),
        (lima_warehouse.id, parts_by_code["DRL-BIT-120"].id, 25, 8),
        (lima_warehouse.id, parts_by_code["TRB-CORE-700"].id, 5, 2),
    ]

    for warehouse_id, part_id, quantity, min_threshold in stock_seed:
        existing_stock = db.scalar(
            select(StockItem).where(
                StockItem.warehouse_id == warehouse_id,
                StockItem.part_id == part_id,
            )
        )
        if existing_stock is None:
            db.add(
                StockItem(
                    warehouse_id=warehouse_id,
                    part_id=part_id,
                    quantity=quantity,
                    reserved_quantity=0,
                    min_threshold=min_threshold,
                )
            )

    db.commit()


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_database(db)
    print("Seed completado: almacenes MINA/LIMA, 3 máquinas, repuestos y stock inicial listos.")


if __name__ == "__main__":
    main()
