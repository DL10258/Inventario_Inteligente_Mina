from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import AlertStatus, TelemetryStatus
from app.schemas.alert import AlertRead
from app.services.alert_service import acknowledge_alert, list_alerts, resolve_alert

router = APIRouter(tags=["Alerts"])


@router.get(
    "/alerts",
    response_model=list[AlertRead],
    summary="Listar alertas operativas y predictivas generadas por telemetría",
)
def get_alerts(
    status_filter: AlertStatus | None = Query(default=None, alias="status"),
    severity: TelemetryStatus | None = Query(default=None),
    machine_code: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[AlertRead]:
    return list_alerts(
        db,
        status_filter=status_filter,
        severity=severity,
        machine_code=machine_code,
    )


@router.post(
    "/alerts/{alert_id}/acknowledge",
    response_model=AlertRead,
    summary="Confirmar lectura de una alerta activa (OPEN -> ACKNOWLEDGED)",
)
def post_acknowledge_alert(
    alert_id: int,
    db: Session = Depends(get_db),
) -> AlertRead:
    return acknowledge_alert(db, alert_id=alert_id)


@router.post(
    "/alerts/{alert_id}/resolve",
    response_model=AlertRead,
    summary="Resolver alerta tras cambio de repuesto consumiendo stock reservado en MINA",
)
def post_resolve_alert(
    alert_id: int,
    db: Session = Depends(get_db),
) -> AlertRead:
    return resolve_alert(db, alert_id=alert_id)
