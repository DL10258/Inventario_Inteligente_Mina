import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Query, Request
from fastapi.responses import StreamingResponse

from app.services.event_bus import event_bus

router = APIRouter(tags=["Events (SSE)"])


@router.get(
    "/events/stream",
    summary="Stream en tiempo real (Server-Sent Events) de telemetría, alertas, stock y despachos",
)
async def stream_events(
    request: Request,
    max_events: int | None = Query(
        default=None,
        ge=1,
        le=100,
        description="Límite opcional de eventos a emitir antes de cerrar el stream.",
    ),
) -> StreamingResponse:
    async def event_generator() -> AsyncIterator[str]:
        queue = event_bus.subscribe()
        sent_count = 0
        try:
            yield 'event: connected\ndata: {"status": "subscribed"}\n\n'
            sent_count += 1
            if max_events is not None and sent_count >= max_events:
                return

            while True:
                if await request.is_disconnected():
                    break
                try:
                    payload = await asyncio.wait_for(queue.get(), timeout=15.0)
                except TimeoutError:
                    yield ": ping\n\n"
                    continue

                event_name = payload["event"]
                serialized = json.dumps(payload, ensure_ascii=False)
                yield f"event: {event_name}\ndata: {serialized}\n\n"
                sent_count += 1
                if max_events is not None and sent_count >= max_events:
                    return
        finally:
            event_bus.unsubscribe(queue)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
