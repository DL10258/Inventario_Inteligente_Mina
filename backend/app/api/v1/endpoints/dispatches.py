from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.enums import (
    DispatchOrderStatus,
    DispatchPriority,
    DispatchRequestSource,
)
from app.schemas.dispatch import DispatchOrderRead, ManualDispatchCreate
from app.services.dispatch_service import (
    cancel_dispatch_order,
    create_manual_dispatch,
    deliver_dispatch_order,
    list_dispatches,
    ship_dispatch_order,
)

router = APIRouter(tags=["Dispatches"])


@router.get(
    "/dispatches",
    response_model=list[DispatchOrderRead],
    summary="Listar órdenes de despacho entre Almacén Central Lima y Unidad Minera",
)
def get_dispatches(
    status_filter: DispatchOrderStatus | None = Query(default=None, alias="status"),
    priority: DispatchPriority | None = Query(default=None),
    request_source: DispatchRequestSource | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[DispatchOrderRead]:
    return list_dispatches(
        db,
        status_filter=status_filter,
        priority=priority,
        request_source=request_source,
    )


@router.post(
    "/dispatches",
    response_model=DispatchOrderRead,
    status_code=status.HTTP_201_CREATED,
    summary="Crear manualmente un pedido de reposición/despacho entre almacenes",
)
def post_create_manual_dispatch(
    payload: ManualDispatchCreate,
    db: Session = Depends(get_db),
) -> DispatchOrderRead:
    return create_manual_dispatch(db, payload=payload)


@router.post(
    "/dispatches/{order_id}/ship",
    response_model=DispatchOrderRead,
    summary="Despachar orden desde almacén origen (PENDING -> IN_TRANSIT)",
)
def post_ship_dispatch(
    order_id: int,
    db: Session = Depends(get_db),
) -> DispatchOrderRead:
    return ship_dispatch_order(db, order_id=order_id)


@router.post(
    "/dispatches/{order_id}/deliver",
    response_model=DispatchOrderRead,
    summary="Confirmar recepción física en almacén destino (IN_TRANSIT -> DELIVERED)",
)
def post_deliver_dispatch(
    order_id: int,
    db: Session = Depends(get_db),
) -> DispatchOrderRead:
    return deliver_dispatch_order(db, order_id=order_id)


@router.post(
    "/dispatches/{order_id}/cancel",
    response_model=DispatchOrderRead,
    summary="Cancelar orden de despacho pendiente (PENDING -> CANCELLED)",
)
def post_cancel_dispatch(
    order_id: int,
    db: Session = Depends(get_db),
) -> DispatchOrderRead:
    return cancel_dispatch_order(db, order_id=order_id)
