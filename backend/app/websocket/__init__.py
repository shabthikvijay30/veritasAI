"""Real-time WebSocket package for VeritasAI."""

from app.websocket.broadcaster import EventBroadcaster, get_event_broadcaster
from app.websocket.events import WebSocketEvent, WebSocketEventType
from app.websocket.manager import ConnectionManager, get_connection_manager
from app.websocket.routes import router as websocket_router

__all__ = [
    "ConnectionManager",
    "EventBroadcaster",
    "WebSocketEvent",
    "WebSocketEventType",
    "get_connection_manager",
    "get_event_broadcaster",
    "websocket_router",
]
