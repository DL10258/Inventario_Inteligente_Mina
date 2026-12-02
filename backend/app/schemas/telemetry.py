from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import TelemetryAction, TelemetryStatus


class TelemetryPayload(BaseModel):
    """Esquema de entrada estricto según docs/chip-contract.md."""

    model_config = ConfigDict(str_strip_whitespace=True)

    machine_id: str = Field(..., min_length=1, max_length=64, examples=["EPI-282-03"])
    component_code: str = Field(..., min_length=1, max_length=64, examples=["DRL-BIT-120"])
    status: TelemetryStatus = Field(..., examples=[TelemetryStatus.REPLACE_NOW])
    metric_value: float = Field(..., allow_inf_nan=False, examples=[98.2])
    timestamp: datetime = Field(..., examples=["2026-12-01T20:45:00Z"])


class TelemetryAckResponse(BaseModel):
    """Respuesta estándar de recepción de telemetría con trazabilidad operativa."""

    accepted: bool = True
    message: str
    telemetry: TelemetryPayload
    received_at: datetime
    action: TelemetryAction
    alert_id: int | None = None
    dispatch_order_code: str | None = None
    reserved_in_mine: bool = False


class TelemetryBatchPayload(BaseModel):
    """Lote de lecturas almacenadas offline por un sensor/gateway en zonas sin cobertura."""

    readings: list[TelemetryPayload] = Field(..., min_length=1, max_length=500)


class TelemetryBatchAckResponse(BaseModel):
    """Resumen de procesamiento ordenado cronológicamente para un lote de telemetría."""

    total_received: int
    processed_count: int
    ignored_stale_count: int
    results: list[TelemetryAckResponse]
