"""Read-only Settings endpoints for system status and diagnostics (never exposes secrets)."""

from __future__ import annotations

from fastapi import APIRouter

from app.config import check_configuration, get_settings
from app.db import check_database_connection
from app.schemas.settings import (
    DiagnosticCheckItem,
    DiagnosticsResponse,
    SystemStatusResponse,
)
from app.utils.time import utc_now_iso
from app.websocket import get_connection_manager

router = APIRouter(prefix="/settings", tags=["Settings"])


def _check_langgraph_ready() -> tuple[bool, str]:
    """Verify LangGraph StateGraph workflow symbols are importable and ready."""
    try:
        from app.graph.workflow import build_workflow  # noqa: F401

        return True, "LangGraph StateGraph workflow engine is initialized and ready."
    except Exception as exc:
        return False, f"LangGraph initialization check failed: {type(exc).__name__}."


def _check_websocket_ready() -> tuple[bool, str]:
    """Verify WebSocket ConnectionManager is initialized."""
    try:
        manager = get_connection_manager()
        if manager is None:
            return False, "WebSocket ConnectionManager is unavailable."
        return True, "WebSocket streaming manager is active at /ws/investigations/{id}."
    except Exception as exc:
        return False, f"WebSocket check failed: {type(exc).__name__}."


@router.get(
    "/system-status",
    response_model=SystemStatusResponse,
    summary="Get system service readiness status",
)
async def get_system_status() -> SystemStatusResponse:
    """Return high-level service readiness flags without exposing any secrets."""
    settings = get_settings()
    config = check_configuration(settings)
    db_ok = check_database_connection()
    langgraph_ok, _ = _check_langgraph_ready()
    ws_ok, _ = _check_websocket_ready()

    return SystemStatusResponse(
        gemini=config.gemini_configured,
        tavily=config.tavily_configured,
        database=db_ok,
        langgraph=langgraph_ok,
        websocket=ws_ok,
        version=settings.APP_VERSION,
        environment="Development" if settings.DEBUG else "Production",
        server_time=utc_now_iso(),
    )


@router.get(
    "/diagnostics",
    response_model=DiagnosticsResponse,
    summary="Run system diagnostics check",
)
async def run_system_diagnostics() -> DiagnosticsResponse:
    """Execute a safe system-wide diagnostic check across configuration and subsystems."""
    settings = get_settings()
    config = check_configuration(settings)
    db_ok = check_database_connection()
    langgraph_ok, langgraph_msg = _check_langgraph_ready()
    ws_ok, ws_msg = _check_websocket_ready()

    gemini_errors = [
        e for e in config.errors if "GEMINI_API_KEY" in e or ".env" in e
    ]
    tavily_errors = [
        e for e in config.errors if "TAVILY_API_KEY" in e or ".env" in e
    ]

    checks = [
        DiagnosticCheckItem(
            key="gemini",
            label="Gemini configured",
            passed=config.gemini_configured,
            status_text="✓ Gemini configured" if config.gemini_configured else "✗ Gemini not configured",
            explanation=(
                f"Google Gemini client is configured using model {settings.GEMINI_MODEL}."
                if config.gemini_configured
                else (
                    "; ".join(gemini_errors)
                    if gemini_errors
                    else "GEMINI_API_KEY is missing or invalid in environment configuration."
                )
            ),
        ),
        DiagnosticCheckItem(
            key="tavily",
            label="Tavily configured",
            passed=config.tavily_configured,
            status_text="✓ Tavily configured" if config.tavily_configured else "✗ Tavily not configured",
            explanation=(
                "Tavily Search API credentials passed format validation."
                if config.tavily_configured
                else (
                    "; ".join(tavily_errors)
                    if tavily_errors
                    else "TAVILY_API_KEY is missing or invalid in environment configuration."
                )
            ),
        ),
        DiagnosticCheckItem(
            key="database",
            label="Database connected",
            passed=db_ok,
            status_text="✓ Database connected" if db_ok else "✗ Database disconnected",
            explanation=(
                "SQLite database responded to connectivity check (WAL mode enabled)."
                if db_ok
                else "Unable to establish a connection to the SQLite database."
            ),
        ),
        DiagnosticCheckItem(
            key="langgraph",
            label="LangGraph initialized",
            passed=langgraph_ok,
            status_text="✓ LangGraph initialized" if langgraph_ok else "✗ LangGraph unavailable",
            explanation=langgraph_msg,
        ),
        DiagnosticCheckItem(
            key="websocket",
            label="WebSocket available",
            passed=ws_ok,
            status_text="✓ WebSocket available" if ws_ok else "✗ WebSocket unavailable",
            explanation=ws_msg,
        ),
    ]

    return DiagnosticsResponse(
        healthy=all(item.passed for item in checks),
        environment="Development" if settings.DEBUG else "Production",
        version=settings.APP_VERSION,
        checked_at=utc_now_iso(),
        checks=checks,
    )
