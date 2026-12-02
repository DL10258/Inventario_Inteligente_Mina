from datetime import datetime

from pydantic import BaseModel

from app.models.enums import AlertStatus, TelemetryStatus


class AlertRead(BaseModel):
    id: int
    machine_id: int
    machine_code: str
    machine_name: str
    part_id: int
    component_code: str
    part_name: str
    severity: TelemetryStatus
    status: AlertStatus
    metric_value: float
    occurrence_count: int
    reserved_in_mine: bool
    sensor_timestamp: datetime
    last_seen_at: datetime
    resolved_at: datetime | None = None
    message: str | None = None
    created_at: datetime
