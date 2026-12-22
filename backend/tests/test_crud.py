"""Unit tests for Phase 5 SQLAlchemy models and CRUD operations."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker

from app.db import crud
from app.db.models import AgentLogORM, EvidenceRecordORM
from app.db.session import init_db
from app.graph.state import NodeLogEntry, NodeStatus
from app.schemas.evidence import (
    CredibilityLevel,
    EvidenceItem,
    EvidenceStance,
    SourceCategory,
)


@pytest.fixture
def db_session(tmp_path: Path):
    db_file = tmp_path / "crud_test.db"
    engine = create_engine(
        f"sqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _pragmas(conn, _record):
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON;")
        cur.close()

    init_db(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _sample_evidence() -> list[EvidenceItem]:
    return [
        EvidenceItem(
            evidence_id="EVID-001",
            title="Primary CDC Report",
            url="https://www.cdc.gov/report-1",
            canonical_url="https://cdc.gov/report-1",
            publisher="CDC",
            publication_date="2026-04-01",
            retrieved_date="2026-12-22T04:00:00+00:00",
            snippet="Official supporting finding.",
            source_type=SourceCategory.GOVERNMENT,
            credibility_level=CredibilityLevel.HIGH,
            credibility_score=92,
            query="health claim",
            stance=EvidenceStance.SUPPORTING,
        ),
        EvidenceItem(
            evidence_id="EVID-002",
            title="Rebuttal Analysis",
            url="https://www.reuters.com/analysis-2",
            canonical_url="https://reuters.com/analysis-2",
            publisher="Reuters",
            publication_date=None,
            retrieved_date="2026-12-22T04:00:00+00:00",
            snippet="Contextual caveats noted.",
            source_type=SourceCategory.NEWS,
            credibility_level=CredibilityLevel.HIGH,
            credibility_score=80,
            query="health claim",
            stance=EvidenceStance.OPPOSING,
        ),
    ]


def test_crud_full_lifecycle_and_cascade_delete(db_session) -> None:
    inv_id = str(uuid.uuid4())
    created = crud.create_investigation(
        db_session,
        investigation_id=inv_id,
        claim="Regular exercise lowers blood pressure.",
        status="PENDING",
    )
    assert created.id == inv_id
    assert created.status == "PENDING"

    crud.save_evidence(db_session, inv_id, _sample_evidence())
    crud.save_logs(
        db_session,
        inv_id,
        [
            NodeLogEntry(
                node_name="normalize_claim",
                status=NodeStatus.COMPLETED,
                message="Claim normalized.",
                timestamp="2026-12-22T04:00:01+00:00",
                duration_ms=2.5,
            )
        ],
    )
    updated = crud.update_investigation(
        db_session,
        inv_id,
        normalized_claim="Regular exercise lowers blood pressure.",
        status="COMPLETED",
        verdict="SUPPORTED",
        confidence=0.88,
        summary="Strong supporting evidence.",
        completed_at="2026-12-22T04:00:05+00:00",
        duration_ms=4120.0,
    )
    assert updated is not None and updated.verdict == "SUPPORTED"

    fetched = crud.get_investigation(db_session, inv_id)
    assert fetched is not None
    assert len(fetched.evidence_items) == 2
    assert len(fetched.agent_logs) == 1

    rows, total = crud.list_investigations(db_session, verdict="SUPPORTED", query="exercise")
    assert total == 1
    assert rows[0].id == inv_id

    assert crud.delete_investigation(db_session, inv_id) is True
    assert crud.get_investigation(db_session, inv_id) is None
    assert db_session.scalars(select(EvidenceRecordORM)).all() == []
    assert db_session.scalars(select(AgentLogORM)).all() == []
    assert crud.delete_investigation(db_session, inv_id) is False
