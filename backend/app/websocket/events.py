"""Strongly typed Pydantic models for real-time WebSocket events."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from app.utils.time import utc_now_iso


class WebSocketEventType(str, Enum):
    """Canonical event types broadcast over ``/ws/investigations/{investigation_id}``."""

    INVESTIGATION_STARTED = "investigation_started"
    CLAIM_NORMALIZED = "claim_normalized"
    AGENT_STARTED = "agent_started"
    AGENT_PROGRESS = "agent_progress"
    AGENT_COMPLETED = "agent_completed"
    EVIDENCE_FOUND = "evidence_found"
    EVIDENCE_PROCESSED = "evidence_processed"
    EVIDENCE_DEDUPLICATED = "evidence_deduplicated"
    ANALYST_STARTED = "analyst_started"
    ANALYST_COMPLETED = "analyst_completed"
    FOLLOW_UP_STARTED = "follow_up_started"
    FOLLOW_UP_COMPLETED = "follow_up_completed"
    JUDGE_STARTED = "judge_started"
    JUDGE_COMPLETED = "judge_completed"
    INVESTIGATION_COMPLETED = "investigation_completed"
    NODE_TRANSFER = "node_transfer"
    WARNING = "warning"
    ERROR = "error"
    HEARTBEAT = "heartbeat"


class WebSocketEvent(BaseModel):
    """Structured event payload sent to connected WebSocket clients."""

    event_type: WebSocketEventType
    investigation_id: str
    timestamp: str = Field(default_factory=utc_now_iso)
    agent: str = Field(default="SYSTEM")
    status: str = Field(default="INFO")
    message: str
    progress: int = Field(default=0, ge=0, le=100)
    payload: dict[str, Any] = Field(default_factory=dict)
