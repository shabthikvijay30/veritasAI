"""Pydantic schemas for Settings system-status and diagnostics API endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SystemStatusResponse(BaseModel):
    """Secret-free live readiness flags for core VeritasAI subsystems."""

    gemini: bool
    tavily: bool
    database: bool
    langgraph: bool
    websocket: bool
    version: str
    environment: str = Field(..., examples=["Development"])
    server_time: str = Field(..., description="UTC ISO-8601 server timestamp.")


class DiagnosticCheckItem(BaseModel):
    """Single diagnostic check result returned by ``GET /api/settings/diagnostics``."""

    key: str
    label: str
    passed: bool
    status_text: str
    explanation: str


class DiagnosticsResponse(BaseModel):
    """System-wide configuration and connectivity self-check report (no secrets)."""

    healthy: bool
    environment: str
    version: str
    checked_at: str
    checks: list[DiagnosticCheckItem] = Field(default_factory=list)
