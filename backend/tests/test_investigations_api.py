"""Integration tests for Phase 5 REST API endpoints and async workflow execution."""

from __future__ import annotations

import uuid
from pathlib import Path
from unittest.mock import AsyncMock

import httpx
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.db.session import get_db, init_db
from app.graph import WorkflowDependencies
from app.main import app
from app.schemas.agent import (
    AgentResponse,
    AnalystReport,
    ConfidenceLevel,
    JudgeVerdict,
    ResearchOutput,
    VerdictType,
)
from app.schemas.debate import AgentRole, DebateArgument, EvidenceReference
from app.schemas.evidence import (
    CredibilityLevel,
    CredibilityTier,
    EvidenceItem,
    EvidenceStance,
    SourceCategory,
    SourceMetadata,
)
from app.services.credibility_service import CredibilityService
from app.services.evidence_processor import EvidenceProcessor
from app.services.investigation_service import (
    InvestigationService,
    get_investigation_service,
)
from app.services.source_validator import SourceValidator


def _make_mock_deps(*, fail_workflow: bool = False) -> WorkflowDependencies:
    ev = EvidenceItem(
        evidence_id="EVID-001",
        title="Nature Trial",
        url="https://www.nature.com/articles/trial-1",
        canonical_url="https://nature.com/articles/trial-1",
        publisher="Nature",
        publication_date="2026-06-01",
        retrieved_date="2026-12-22T04:00:00+00:00",
        snippet="Controlled trial finding supporting the claim.",
        source_type=SourceCategory.PEER_REVIEWED,
        credibility_level=CredibilityLevel.HIGH,
        credibility_score=94,
        query="exercise bp",
        stance=EvidenceStance.SUPPORTING,
        source_metadata=SourceMetadata(
            domain="nature.com",
            publisher="Nature",
            category=SourceCategory.PEER_REVIEWED,
            credibility_tier=CredibilityTier.TIER_1,
            is_https=True,
            reputation_level="high",
            matched_rule="peer_reviewed_domain",
            explanation="Peer-reviewed source.",
        ),
    )

    pro = AsyncMock()
    con = AsyncMock()
    analyst = AsyncMock()
    judge = AsyncMock()

    if fail_workflow:
        # Force empty claim path or unexpected crash via patched run_investigation in test.
        pro.run.side_effect = RuntimeError("Forced failure")
        con.run.side_effect = RuntimeError("Forced failure")
    else:
        pro.run.return_value = AgentResponse(
            agent_role=AgentRole.PRO_RESEARCHER,
            success=True,
            data=ResearchOutput(
                agent_role=AgentRole.PRO_RESEARCHER,
                stance=EvidenceStance.SUPPORTING,
                supporting_arguments=[
                    DebateArgument(
                        argument_id="PRO-01",
                        agent_role=AgentRole.PRO_RESEARCHER,
                        stance=EvidenceStance.SUPPORTING,
                        claim_text="Exercise reduces resting blood pressure.",
                        reasoning="Supported by EVID-001.",
                        evidence_references=[
                            EvidenceReference(
                                evidence_id="EVID-001",
                                relevance_explanation="Direct RCT evidence.",
                                source_url=ev.canonical_url,
                            )
                        ],
                    )
                ],
                referenced_evidence=[ev],
                evidence_ids=["EVID-001"],
                findings_summary="Strong supporting RCT found.",
                confidence=0.88,
                confidence_level=ConfidenceLevel.HIGH,
            ),
        )
        con.run.return_value = AgentResponse(
            agent_role=AgentRole.CON_RESEARCHER,
            success=True,
            data=ResearchOutput(
                agent_role=AgentRole.CON_RESEARCHER,
                stance=EvidenceStance.OPPOSING,
                findings_summary="No convincing contradictory evidence was found.",
                confidence=0.1,
                confidence_level=ConfidenceLevel.VERY_LOW,
                insufficient_evidence=True,
            ),
        )

    analyst.run.return_value = AgentResponse(
        agent_role=AgentRole.CRITICAL_ANALYST,
        success=True,
        data=AnalystReport(
            overall_assessment="Strong supporting evidence.",
            source_quality_summary="High quality Tier 1 journal.",
            asymmetry_assessment="PRO side substantially stronger.",
            needs_followup_research=False,
        ),
    )
    judge.run.return_value = AgentResponse(
        agent_role=AgentRole.JUDGE,
        success=True,
        model="gemini-2.5-flash",
        data=JudgeVerdict(
            verdict=VerdictType.SUPPORTED,
            summary="Peer-reviewed evidence strongly supports the claim.",
            reasoning="Consistent RCT finding with no credible counter-evidence.",
            confidence=0.89,
            confidence_level=ConfidenceLevel.HIGH,
            evidence_references=[
                EvidenceReference(
                    evidence_id="EVID-001",
                    relevance_explanation="Primary supporting study.",
                    source_url=ev.canonical_url,
                )
            ],
            supporting_evidence_ids=["EVID-001"],
            decisive_factors=["High-credibility peer-reviewed RCT."],
        ),
    )

    sv = SourceValidator()
    cs = CredibilityService()
    ep = EvidenceProcessor(source_validator=sv, credibility_service=cs)
    return WorkflowDependencies(
        pro_researcher=pro,  # type: ignore[arg-type]
        con_researcher=con,  # type: ignore[arg-type]
        critical_analyst=analyst,  # type: ignore[arg-type]
        judge=judge,  # type: ignore[arg-type]
        search_service=AsyncMock(),  # type: ignore[arg-type]
        evidence_processor=ep,
        source_validator=sv,
        credibility_service=cs,
    )


@pytest.fixture
def api_env(tmp_path: Path):
    db_file = tmp_path / "api_test.db"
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
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    service = InvestigationService(
        session_factory=TestingSession,
        workflow_dependencies=_make_mock_deps(),
    )

    def _override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_investigation_service] = lambda: service

    try:
        yield service, TestingSession
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


@pytest.mark.asyncio
async def test_post_get_history_delete_investigation_flow(api_env) -> None:
    service, _session_factory = api_env
    transport = httpx.ASGITransport(app=app)

    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        create_res = await client.post(
            "/api/investigations",
            json={"claim": "Regular aerobic exercise lowers resting blood pressure."},
        )
        assert create_res.status_code == 202
        created = create_res.json()
        inv_id = created["investigation_id"]
        assert uuid.UUID(inv_id)
        assert created["status"] == "PENDING"

        # Await background LangGraph execution completion.
        await service.wait_for_active_tasks()

        detail_res = await client.get(f"/api/investigations/{inv_id}")
        assert detail_res.status_code == 200
        detail = detail_res.json()
        assert detail["status"] == "COMPLETED"
        assert detail["verdict"] == "SUPPORTED"
        assert detail["confidence"] == 0.89
        assert detail["duration_ms"] is not None
        assert len(detail["evidence"]) == 1
        assert detail["evidence"][0]["evidence_id"] == "EVID-001"
        assert len(detail["agent_logs"]) >= 5
        assert detail["report"]["judge_result"]["verdict"] == "SUPPORTED"

        # History endpoint with filters
        hist_res = await client.get("/api/investigations?verdict=SUPPORTED&q=exercise")
        assert hist_res.status_code == 200
        hist = hist_res.json()
        assert hist["total"] == 1
        assert hist["items"][0]["investigation_id"] == inv_id
        assert hist["items"][0]["evidence_count"] == 1

        # Delete endpoint
        del_res = await client.delete(f"/api/investigations/{inv_id}")
        assert del_res.status_code == 200
        assert del_res.json() == {"investigation_id": inv_id, "deleted": True}

        missing_res = await client.get(f"/api/investigations/{inv_id}")
        assert missing_res.status_code == 404
        assert missing_res.json()["error"]["code"] == "NOT_FOUND"


@pytest.mark.asyncio
async def test_api_validation_and_invalid_id_errors(api_env) -> None:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        # Empty claim
        r1 = await client.post("/api/investigations", json={"claim": "   "})
        assert r1.status_code == 422
        assert r1.json()["error"]["code"] == "VALIDATION_ERROR"

        # Too short
        r2 = await client.post("/api/investigations", json={"claim": "short"})
        assert r2.status_code == 422

        # Too long
        r3 = await client.post("/api/investigations", json={"claim": "x" * 601})
        assert r3.status_code == 422

        # Malformed UUID on GET / DELETE
        r4 = await client.get("/api/investigations/not-a-uuid")
        assert r4.status_code == 400
        assert r4.json()["error"]["code"] == "BAD_REQUEST"

        r5 = await client.delete("/api/investigations/not-a-uuid")
        assert r5.status_code == 400
        assert r5.json()["error"]["code"] == "BAD_REQUEST"

        # Unknown valid UUID
        r6 = await client.get(f"/api/investigations/{uuid.uuid4()}")
        assert r6.status_code == 404


@pytest.mark.asyncio
async def test_background_workflow_crash_marks_investigation_failed(
    api_env,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    service, _session_factory = api_env

    async def _boom(*_args, **_kwargs):
        raise RuntimeError("Simulated LangGraph crash")

    monkeypatch.setattr("app.services.investigation_service.run_investigation", _boom)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post(
            "/api/investigations",
            json={"claim": "A realistic viral claim that triggers background failure."},
        )
        assert res.status_code == 202
        inv_id = res.json()["investigation_id"]

        await service.wait_for_active_tasks()

        detail_res = await client.get(f"/api/investigations/{inv_id}")
        assert detail_res.status_code == 200
        detail = detail_res.json()
        assert detail["status"] == "FAILED"
        assert "Simulated LangGraph crash" in (detail["error_message"] or "")
        assert any(log["status"] == "FAILED" for log in detail["agent_logs"])
