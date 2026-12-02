from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.security import verify_telemetry_api_key
from app.db.session import get_db
from app.schemas.telemetry import (
    TelemetryAckResponse,
    TelemetryBatchAckResponse,
    TelemetryBatchPayload,
    TelemetryPayload,
)
from app.services.telemetry_service import process_telemetry_batch, process_telemetry_signal

router = APIRouter(
    tags=["Telemetry"],
    dependencies=[Depends(verify_telemetry_api_key)],
)


@router.post(
    "/telemetry",
    response_model=TelemetryAckResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Recibir señal de telemetría desde el chip/sensor",
)
def ingest_telemetry(
    payload: TelemetryPayload,
    db: Session = Depends(get_db),
) -> TelemetryAckResponse:
    return process_telemetry_signal(db=db, payload=payload)


@router.post(
    "/telemetry/batch",
    response_model=TelemetryBatchAckResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Recibir lote de telemetría almacenada offline y ordenarla cronológicamente",
)
def ingest_telemetry_batch(
    payload: TelemetryBatchPayload,
    db: Session = Depends(get_db),
) -> TelemetryBatchAckResponse:
    return process_telemetry_batch(db=db, batch=payload)
