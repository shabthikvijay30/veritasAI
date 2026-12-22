"""VeritasAI FastAPI application bootstrap (Phase 1 infrastructure)."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.config import get_settings, validate_startup_configuration
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.db import check_database_connection, engine, init_db
from app.middleware import RequestLoggingMiddleware
from app.websocket import websocket_router

settings = get_settings()
configure_logging(debug=settings.DEBUG)
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Manage application startup and shutdown lifecycle events."""
    active_settings = get_settings()
    config_status = validate_startup_configuration(active_settings)
    db_connected = check_database_connection()
    if db_connected:
        init_db()
    logger.info(
        "application_startup",
        application=active_settings.APP_NAME,
        version=active_settings.APP_VERSION,
        debug=active_settings.DEBUG,
        database="connected" if db_connected else "disconnected",
        env_found=config_status.env_found,
        gemini_configured=config_status.gemini_configured,
        tavily_configured=config_status.tavily_configured,
    )
    yield
    engine.dispose()
    logger.info(
        "application_shutdown",
        application=settings.APP_NAME,
        version=settings.APP_VERSION,
    )


def create_app() -> FastAPI:
    """Instantiate and configure the FastAPI application."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_origin_regex=r"^https://veritas[-a-z0-9]*\.vercel\.app$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(RequestLoggingMiddleware)

    register_exception_handlers(app)
    app.include_router(api_router, prefix="/api")
    app.include_router(websocket_router)

    return app


app = create_app()
