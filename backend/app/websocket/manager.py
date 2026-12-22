"""WebSocket room & connection manager with heartbeat and dead-connection cleanup."""

from __future__ import annotations

import asyncio
from collections import defaultdict, deque
from typing import Any

from fastapi import WebSocket

from app.core.logging import get_logger
from app.websocket.events import WebSocketEvent, WebSocketEventType

logger = get_logger(__name__)

_DEFAULT_HISTORY_LIMIT = 200


class ConnectionManager:
    """Manages WebSocket rooms keyed by ``investigation_id``.

    Supports multiple simultaneous viewers per investigation, ordered event
    buffering for late-joining clients, heartbeat emission, and automatic
    cleanup of disconnected sockets.
    """

    def __init__(self, *, history_limit: int = _DEFAULT_HISTORY_LIMIT) -> None:
        self._rooms: dict[str, set[WebSocket]] = defaultdict(set)
        self._history: dict[str, deque[dict[str, Any]]] = defaultdict(
            lambda: deque(maxlen=history_limit)
        )
        self._lock = asyncio.Lock()

    async def connect(
        self,
        investigation_id: str,
        websocket: WebSocket,
        *,
        replay_history: bool = True,
    ) -> None:
        """Accept a WebSocket connection, join its room, and replay buffered events."""
        await websocket.accept()
        async with self._lock:
            self._rooms[investigation_id].add(websocket)
            buffered = list(self._history[investigation_id]) if replay_history else []
            viewer_count = len(self._rooms[investigation_id])

        logger.info(
            "ws_client_connected",
            investigation_id=investigation_id,
            viewer_count=viewer_count,
            replayed_events=len(buffered),
        )

        for event_dict in buffered:
            try:
                await websocket.send_json(event_dict)
            except Exception:
                await self.disconnect(investigation_id, websocket)
                return

    async def disconnect(self, investigation_id: str, websocket: WebSocket) -> None:
        """Remove a WebSocket from a room and clean up empty rooms."""
        async with self._lock:
            room = self._rooms.get(investigation_id)
            if room is not None:
                room.discard(websocket)
                if not room:
                    self._rooms.pop(investigation_id, None)
            remaining = len(self._rooms.get(investigation_id, ()))

        logger.info(
            "ws_client_disconnected",
            investigation_id=investigation_id,
            viewer_count=remaining,
        )

    async def broadcast(
        self,
        event: WebSocketEvent,
        *,
        record_history: bool = True,
    ) -> int:
        """Broadcast a typed ``WebSocketEvent`` to all viewers in the investigation room.

        Returns the number of clients that successfully received the event.
        """
        payload = event.model_dump()
        inv_id = event.investigation_id

        async with self._lock:
            if record_history and event.event_type != WebSocketEventType.HEARTBEAT:
                self._history[inv_id].append(payload)
            sockets = list(self._rooms.get(inv_id, ()))

        if not sockets:
            return 0

        stale: list[WebSocket] = []
        delivered = 0

        for ws in sockets:
            try:
                await ws.send_json(payload)
                delivered += 1
            except Exception as exc:
                logger.warning(
                    "ws_send_failed_cleanup",
                    investigation_id=inv_id,
                    error=str(exc),
                )
                stale.append(ws)

        if stale:
            for ws in stale:
                await self.disconnect(inv_id, ws)

        return delivered

    async def send_heartbeat(
        self,
        investigation_id: str,
        websocket: WebSocket,
        *,
        progress: int = 0,
    ) -> bool:
        """Send a heartbeat ping event directly to a single connected socket."""
        hb = WebSocketEvent(
            event_type=WebSocketEventType.HEARTBEAT,
            investigation_id=investigation_id,
            agent="SYSTEM",
            status="ALIVE",
            message="WebSocket connection active.",
            progress=progress,
            payload={},
        )
        try:
            await websocket.send_json(hb.model_dump())
            return True
        except Exception:
            await self.disconnect(investigation_id, websocket)
            return False

    def get_viewer_count(self, investigation_id: str) -> int:
        """Return active viewer count for an investigation room."""
        return len(self._rooms.get(investigation_id, ()))

    def get_buffered_events(self, investigation_id: str) -> list[dict[str, Any]]:
        """Return a snapshot of buffered events for an investigation."""
        return list(self._history.get(investigation_id, ()))

    def clear_history(self, investigation_id: str) -> None:
        """Clear buffered event history for an investigation."""
        self._history.pop(investigation_id, None)


_default_manager = ConnectionManager()


def get_connection_manager() -> ConnectionManager:
    """Return the shared application ConnectionManager singleton."""
    return _default_manager
