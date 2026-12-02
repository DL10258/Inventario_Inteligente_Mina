from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import MachineStatus, WarehouseCode


class MachineRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    model: str
    area: str
    status: MachineStatus
    last_telemetry_at: datetime | None = None
    active_alerts_count: int = 0


class PartRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    component_code: str
    name: str
    category: str
    unit: str
    criticality: str
    lead_time_hours: int


class StockItemRead(BaseModel):
    id: int
    warehouse_code: WarehouseCode
    warehouse_name: str
    part_id: int
    component_code: str
    part_name: str
    category: str
    criticality: str
    lead_time_hours: int
    quantity: int
    reserved_quantity: int
    available_quantity: int
    min_threshold: int
    pending_inbound: int
    in_transit_inbound: int
    updated_at: datetime
