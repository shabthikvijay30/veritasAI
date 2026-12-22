"""FastAPI WebSocket endpoint for streaming real-time investigation progress."""

from __future__ import annotations

import asyncio
import uuid

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status

from app.core.logging import get_logger
from app.websocket.manager import ConnectionManager, get_connection_manager

logger = get_logger(__name__)

router = APIRouter(tags=["WebSocket"])

DEFAULT_HEARTBEAT_INTERVAL_SECONDS = 20.0


def _is_valid_uuid(value: str) -> bool:
    try:
        uuid.UUID(value)
        return True
    except ValueError:
        return False


@router.websocket("/ws/investigations/{investigation_id}")
async def investigation_websocket(
    websocket: WebSocket,
    investigation_id: str,
    manager: ConnectionManager = Depends(get_connection_manager),
) -> None:
    """Subscribe a client to live WebSocket updates for an investigation.

    Supports multiple simultaneous viewers, replays buffered events on connect,
    emits periodic heartbeats while idle, and cleans up automatically on close.
    """
    if not _is_valid_uuid(investigation_id):
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Invalid investigation ID format.",
        )
        return

    await manager.connect(investigation_id, websocket, replay_history=True)

    try:
        while True:
            try:
                # Wait for optional client ping/message, emitting heartbeat on timeout.
                raw_msg = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=DEFAULT_HEARTBEAT_INTERVAL_SECONDS,
                )
                if raw_msg.strip().lower() == "ping":
                    await manager.send_heartbeat(investigation_id, websocket)
            except TimeoutError:
                ok = await manager.send_heartbeat(investigation_id, websocket)
                if not ok:
                    break
    except WebSocketDisconnect:
        await manager.disconnect(investigation_id, websocket)
    except Exception as exc:
        logger.warning(
            "ws_connection_error",
            investigation_id=investigation_id,
            error=str(exc),
        )
        await manager.disconnect(investigation_id, websocket)
