import asyncio
import threading
from contextlib import suppress
from datetime import datetime, timezone
from typing import Any


def ensure_utc(dt: datetime) -> datetime:
    """Normaliza un datetime naive o con zona horaria a UTC consciente."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


class EventBus:
    """Bus thread-safe en memoria para publicar eventos en tiempo real vía SSE."""

    def __init__(self) -> None:
        self._loop: asyncio.AbstractEventLoop | None = None
        self._subscribers: set[asyncio.Queue[dict[str, Any]]] = set()
        self._lock = threading.Lock()

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        with self._lock:
            self._loop = loop

    def subscribe(self) -> asyncio.Queue[dict[str, Any]]:
        queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue(maxsize=256)
        with self._lock:
            self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[dict[str, Any]]) -> None:
        with self._lock:
            self._subscribers.discard(queue)

    def publish(self, event_type: str, data: dict[str, Any]) -> None:
        with self._lock:
            loop = self._loop
            subscribers = list(self._subscribers)

        if not subscribers or loop is None or loop.is_closed() or not loop.is_running():
            return

        payload: dict[str, Any] = {
            "event": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "data": data,
        }

        def _dispatch() -> None:
            for queue in subscribers:
                with suppress(asyncio.QueueFull):
                    queue.put_nowait(payload)

        with suppress(RuntimeError):
            loop.call_soon_threadsafe(_dispatch)


event_bus = EventBus()
