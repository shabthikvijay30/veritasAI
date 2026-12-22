"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from app.config import get_settings
from app.db import check_database_connection
from app.schemas.health import HealthResponse
from app.utils.time import utc_now_iso

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse, summary="Check service health")
async def get_health() -> HealthResponse:
    """Return service status, database connectivity, and API key readiness flags."""
    settings = get_settings()
    db_connected = check_database_connection()

    return HealthResponse(
        status="healthy" if db_connected else "degraded",
        application=settings.APP_NAME,
        version=settings.APP_VERSION,
        database="connected" if db_connected else "disconnected",
        gemini_configured=settings.gemini_configured,
        tavily_configured=settings.tavily_configured,
        timestamp=utc_now_iso(),
    )
