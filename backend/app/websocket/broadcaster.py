"""Typed WebSocket event broadcaster with optional batching for low-priority updates."""

from __future__ import annotations

from typing import Any

from app.core.logging import get_logger
from app.websocket.events import WebSocketEvent, WebSocketEventType
from app.websocket.manager import ConnectionManager, get_connection_manager

logger = get_logger(__name__)


class EventBroadcaster:
    """High-level publisher translating workflow milestones into WebSocket events."""

    def __init__(self, manager: ConnectionManager | None = None) -> None:
        self._manager = manager or get_connection_manager()
        self._low_priority_buffer: dict[str, list[WebSocketEvent]] = {}

    @property
    def manager(self) -> ConnectionManager:
        return self._manager

    async def publish(
        self,
        *,
        event_type: WebSocketEventType,
        investigation_id: str,
        agent: str,
        status: str,
        message: str,
        progress: int,
        payload: dict[str, Any] | None = None,
    ) -> int:
        """Construct and immediately broadcast a strongly typed WebSocketEvent."""
        clamped_progress = max(0, min(100, int(progress)))
        event = WebSocketEvent(
            event_type=event_type,
            investigation_id=investigation_id,
            agent=agent,
            status=status,
            message=message,
            progress=clamped_progress,
            payload=payload or {},
        )
        logger.debug(
            "ws_event_publish",
            event_type=event.event_type.value,
            investigation_id=investigation_id,
            agent=agent,
            progress=clamped_progress,
        )
        return await self._manager.broadcast(event)

    def queue_low_priority(
        self,
        *,
        event_type: WebSocketEventType,
        investigation_id: str,
        agent: str,
        status: str,
        message: str,
        progress: int,
        payload: dict[str, Any] | None = None,
    ) -> None:
        """Buffer a low-priority event to avoid flooding clients."""
        event = WebSocketEvent(
            event_type=event_type,
            investigation_id=investigation_id,
            agent=agent,
            status=status,
            message=message,
            progress=max(0, min(100, int(progress))),
            payload=payload or {},
        )
        self._low_priority_buffer.setdefault(investigation_id, []).append(event)

    async def flush_low_priority(self, investigation_id: str) -> int:
        """Coalesce and broadcast buffered low-priority events as one summary event."""
        queued = self._low_priority_buffer.pop(investigation_id, [])
        if not queued:
            return 0
        if len(queued) == 1:
            return await self._manager.broadcast(queued[0])

        latest = queued[-1]
        batched = WebSocketEvent(
            event_type=latest.event_type,
            investigation_id=investigation_id,
            agent=latest.agent,
            status=latest.status,
            message=f"{latest.message} (+{len(queued) - 1} batched updates)",
            progress=latest.progress,
            payload={
                "batched_count": len(queued),
                "items": [ev.payload for ev in queued],
            },
        )
        return await self._manager.broadcast(batched)


_default_broadcaster = EventBroadcaster()


def get_event_broadcaster() -> EventBroadcaster:
    """Return the shared application EventBroadcaster singleton."""
    return _default_broadcaster
