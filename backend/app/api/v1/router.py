from fastapi import APIRouter

from app.api.v1.endpoints import (
    alerts,
    dispatches,
    events,
    health,
    inventory,
    telemetry,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(telemetry.router)
api_router.include_router(inventory.router)
api_router.include_router(alerts.router)
api_router.include_router(dispatches.router)
api_router.include_router(events.router)
