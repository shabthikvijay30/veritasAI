"""Database session bootstrap and table initialization helpers."""

from __future__ import annotations

from sqlalchemy.engine import Engine

from app.core.logging import get_logger
from app.db.database import Base, SessionLocal, check_database_connection, engine, get_db

logger = get_logger(__name__)


def init_db(target_engine: Engine | None = None) -> None:
    """Create all registered SQLAlchemy tables if they do not yet exist."""
    # Import ORM models so metadata includes all tables before create_all.
    import app.db.models  # noqa: F401

    bind = target_engine or engine
    Base.metadata.create_all(bind=bind)
    logger.info("database_tables_initialized")


__all__ = [
    "Base",
    "SessionLocal",
    "check_database_connection",
    "engine",
    "get_db",
    "init_db",
]
