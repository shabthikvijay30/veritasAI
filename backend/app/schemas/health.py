"""Health check response schema."""

from __future__ import annotations

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Service health and configuration readiness payload."""

    status: str = Field(..., examples=["healthy"])
    application: str = Field(..., examples=["VeritasAI"])
    version: str = Field(..., examples=["1.0.0"])
    database: str = Field(..., examples=["connected"])
    gemini_configured: bool = Field(..., examples=[False])
    tavily_configured: bool = Field(..., examples=[False])
    timestamp: str = Field(..., description="UTC ISO-8601 timestamp.")
