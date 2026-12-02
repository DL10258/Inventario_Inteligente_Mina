from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import (
    DispatchOrderStatus,
    DispatchPriority,
    DispatchRequestSource,
    WarehouseCode,
)


class ManualDispatchCreate(BaseModel):
    """Solicitud manual de reposición/envío de repuesto entre almacenes."""

    model_config = ConfigDict(str_strip_whitespace=True)

    component_code: str = Field(..., min_length=1, max_length=64)
    quantity: int = Field(..., ge=1, le=1000)
    priority: DispatchPriority = DispatchPriority.NORMAL
    origin_warehouse_code: WarehouseCode = WarehouseCode.LIMA
    destination_warehouse_code: WarehouseCode = WarehouseCode.MINA
    target_machine_code: str | None = Field(default=None, max_length=64)
    requested_by: str = Field(default="Operador Manual", min_length=1, max_length=100)
    notes: str | None = Field(default=None, max_length=255)


class DispatchOrderRead(BaseModel):
    id: int
    order_code: str
    origin_warehouse_code: WarehouseCode
    destination_warehouse_code: WarehouseCode
    part_id: int
    component_code: str
    part_name: str
    alert_id: int | None = None
    target_machine_code: str | None = None
    quantity: int
    status: DispatchOrderStatus
    priority: DispatchPriority
    request_source: DispatchRequestSource
    requested_by: str | None = None
    notes: str | None = None
    created_at: datetime
    dispatched_at: datetime | None = None
    delivered_at: datetime | None = None
