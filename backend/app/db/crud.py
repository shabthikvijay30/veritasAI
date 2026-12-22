"""Reusable CRUD operations for investigations, evidence, and agent logs."""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, load_only, selectinload

from app.core.logging import get_logger
from app.db.models import AgentLogORM, EvidenceRecordORM, Investigation
from app.graph.state import NodeLogEntry
from app.schemas.evidence import EvidenceItem
from app.utils.time import utc_now_iso

logger = get_logger(__name__)


def create_investigation(
    db: Session,
    *,
    investigation_id: str,
    claim: str,
    status: str = "PENDING",
    started_at: str | None = None,
    category: str | None = None,
    category_confidence: float | None = None,
    category_reason: str | None = None,
) -> Investigation:
    """Insert a new investigation record and return it."""
    record = Investigation(
        id=investigation_id,
        claim=claim,
        category=category,
        category_confidence=category_confidence,
        category_reason=category_reason,
        status=status,
        started_at=started_at or utc_now_iso(),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    logger.info("db_investigation_created", investigation_id=record.id, status=record.status)
    return record


def update_investigation(
    db: Session,
    investigation_id: str,
    *,
    normalized_claim: str | None = None,
    category: str | None = None,
    category_confidence: float | None = None,
    category_reason: str | None = None,
    status: str | None = None,
    verdict: str | None = None,
    confidence: float | None = None,
    summary: str | None = None,
    completed_at: str | None = None,
    duration_ms: float | None = None,
    error_message: str | None = None,
    report_json: str | None = None,
) -> Investigation | None:
    """Update fields on an existing investigation record."""
    record = db.get(Investigation, investigation_id)
    if record is None:
        return None

    if normalized_claim is not None:
        record.normalized_claim = normalized_claim
    if category is not None:
        record.category = category
    if category_confidence is not None:
        record.category_confidence = category_confidence
    if category_reason is not None:
        record.category_reason = category_reason
    if status is not None:
        record.status = status
    if verdict is not None:
        record.verdict = verdict
    if confidence is not None:
        record.confidence = confidence
    if summary is not None:
        record.summary = summary
    if completed_at is not None:
        record.completed_at = completed_at
    if duration_ms is not None:
        record.duration_ms = duration_ms
    if error_message is not None:
        record.error_message = error_message
    if report_json is not None:
        record.report_json = report_json

    db.commit()
    db.refresh(record)
    logger.info(
        "db_investigation_updated",
        investigation_id=record.id,
        status=record.status,
        verdict=record.verdict,
    )
    return record


def save_evidence(
    db: Session,
    investigation_id: str,
    evidence_items: Sequence[EvidenceItem],
    *,
    replace_existing: bool = True,
) -> list[EvidenceRecordORM]:
    """Persist EvidenceItem records for an investigation."""
    if replace_existing:
        existing = db.scalars(
            select(EvidenceRecordORM).where(
                EvidenceRecordORM.investigation_id == investigation_id
            )
        ).all()
        for row in existing:
            db.delete(row)
        db.flush()

    orm_rows: list[EvidenceRecordORM] = []
    for item in evidence_items:
        row = EvidenceRecordORM(
            investigation_id=investigation_id,
            evidence_id=item.evidence_id,
            stance=item.stance.value,
            title=item.title,
            url=item.url,
            canonical_url=item.canonical_url,
            publisher=item.publisher,
            publication_date=item.publication_date,
            retrieved_date=item.retrieved_date,
            source_type=item.source_type.value,
            credibility_level=item.credibility_level.value,
            credibility_score=item.credibility_score,
            summary=item.snippet,
            is_duplicate=item.is_duplicate,
            duplicate_of=item.duplicate_of,
        )
        db.add(row)
        orm_rows.append(row)

    db.commit()
    logger.info(
        "db_evidence_saved",
        investigation_id=investigation_id,
        count=len(orm_rows),
    )
    return orm_rows


def save_logs(
    db: Session,
    investigation_id: str,
    logs: Sequence[NodeLogEntry],
) -> list[AgentLogORM]:
    """Persist structured workflow/agent log entries for an investigation."""
    orm_rows: list[AgentLogORM] = []
    for entry in logs:
        row = AgentLogORM(
            investigation_id=investigation_id,
            agent_name=entry.node_name,
            status=entry.status.value,
            message=entry.message,
            timestamp=entry.timestamp,
            duration_ms=entry.duration_ms,
            attempt=entry.attempt,
            detail=entry.detail,
        )
        db.add(row)
        orm_rows.append(row)

    db.commit()
    logger.info(
        "db_logs_saved",
        investigation_id=investigation_id,
        count=len(orm_rows),
    )
    return orm_rows


def add_single_log(
    db: Session,
    investigation_id: str,
    *,
    agent_name: str,
    status: str,
    message: str,
    timestamp: str | None = None,
    duration_ms: float | None = None,
    attempt: int = 1,
    detail: str | None = None,
) -> AgentLogORM:
    """Append a single agent/system log row."""
    row = AgentLogORM(
        investigation_id=investigation_id,
        agent_name=agent_name,
        status=status,
        message=message,
        timestamp=timestamp or utc_now_iso(),
        duration_ms=duration_ms,
        attempt=attempt,
        detail=detail,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


def get_investigation(db: Session, investigation_id: str) -> Investigation | None:
    """Fetch a single investigation with eagerly loaded evidence and logs."""
    stmt = (
        select(Investigation)
        .options(
            selectinload(Investigation.evidence_items),
            selectinload(Investigation.agent_logs),
        )
        .where(Investigation.id == investigation_id)
    )
    return db.scalars(stmt).first()


def list_investigations(
    db: Session,
    *,
    limit: int = 20,
    offset: int = 0,
    status: str | None = None,
    verdict: str | None = None,
    category: str | None = None,
    query: str | None = None,
) -> tuple[list[Investigation], int]:
    """List investigations ordered newest-first with optional filtering and total count."""
    conditions = []
    if status:
        conditions.append(Investigation.status == status.strip().upper())
    if verdict:
        conditions.append(Investigation.verdict == verdict.strip().upper())
    if category and category.strip():
        conditions.append(Investigation.category == category.strip())
    if query and query.strip():
        pattern = f"%{query.strip()}%"
        conditions.append(
            or_(
                Investigation.claim.ilike(pattern),
                Investigation.normalized_claim.ilike(pattern),
            )
        )

    count_stmt = select(func.count(Investigation.id))
    data_stmt = (
        select(Investigation)
        .options(
            selectinload(Investigation.evidence_items).load_only(
                EvidenceRecordORM.id,
                EvidenceRecordORM.is_duplicate,
            )
        )
        .order_by(Investigation.started_at.desc())
        .limit(limit)
        .offset(offset)
    )

    if conditions:
        count_stmt = count_stmt.where(*conditions)
        data_stmt = data_stmt.where(*conditions)

    total = int(db.scalar(count_stmt) or 0)
    rows = list(db.scalars(data_stmt).all())
    return rows, total


def delete_investigation(db: Session, investigation_id: str) -> bool:
    """Delete an investigation and cascade-delete linked evidence and logs."""
    record = db.get(Investigation, investigation_id)
    if record is None:
        return False

    db.delete(record)
    db.commit()
    logger.info("db_investigation_deleted", investigation_id=investigation_id)
    return True
