"""Database session bootstrap, table initialization, and lightweight SQLite migrations."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.core.logging import get_logger
from app.db.database import Base, SessionLocal, check_database_connection, engine, get_db

logger = get_logger(__name__)


def _migrate_investigation_category_columns(target_engine: Engine) -> None:
    """Safely add category columns to existing SQLite ``investigations`` tables."""
    if not str(target_engine.url).startswith("sqlite"):
        return

    expected_columns = {
        "category": "VARCHAR(64)",
        "category_confidence": "FLOAT",
        "category_reason": "TEXT",
    }

    with target_engine.begin() as conn:
        rows = conn.execute(text("PRAGMA table_info(investigations)")).fetchall()
        existing = {row[1] for row in rows}
        for col_name, col_type in expected_columns.items():
            if col_name not in existing:
                conn.execute(
                    text(f"ALTER TABLE investigations ADD COLUMN {col_name} {col_type}")
                )
                logger.info("db_column_migrated", table="investigations", column=col_name)


def init_db(target_engine: Engine | None = None) -> None:
    """Create all registered SQLAlchemy tables and apply safe column migrations."""
    # Import ORM models so metadata includes all tables before create_all.
    import app.db.models  # noqa: F401

    bind = target_engine or engine
    Base.metadata.create_all(bind=bind)
    _migrate_investigation_category_columns(bind)
    logger.info("database_tables_initialized")


__all__ = [
    "Base",
    "SessionLocal",
    "check_database_connection",
    "engine",
    "get_db",
    "init_db",
]
