"""End-to-end multi-agent system tests covering all 4 verdict scenarios.

Exercises FastAPI REST API + InvestigationService + ProgressService + LangGraph
workflow + real EvidenceProcessor/SourceValidator/CredibilityService + SQLite
persistence + WebSocket EventBroadcaster simultaneously.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import httpx
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from app.agents import (
    ConResearcherAgent,
    CriticalAnalystAgent,
    JudgeAgent,
    ProResearcherAgent,
)
from app.db.session import get_db, init_db
from app.graph import WorkflowDependencies
from app.main import app
from app.services.credibility_service import CredibilityService
from app.services.evidence_processor import EvidenceProcessor
from app.services.gemini_client import GeminiClient
from app.services.investigation_service import (
    InvestigationService,
    get_investigation_service,
)
from app.services.progress_service import ProgressService
from app.services.search_service import SearchService
from app.services.source_validator import SourceValidator
from app.services.tavily_client import TavilyClient
from app.websocket.broadcaster import EventBroadcaster
from app.websocket.manager import ConnectionManager


def _gemini_response_json(payload: dict[str, Any]) -> httpx.Response:
    return httpx.Response(
        200,
        json={
            "candidates": [
                {
                    "content": {"parts": [{"text": json.dumps(payload)}]},
                    "finishReason": "STOP",
                }
            ],
            "usageMetadata": {"promptTokenCount": 20, "candidatesTokenCount": 15, "totalTokenCount": 35},
        },
    )


def _build_e2e_service(
    tmp_path: Path,
    *,
    scenario: str,
) -> tuple[InvestigationService, ConnectionManager, Any]:
    db_file = tmp_path / f"e2e_{scenario}.db"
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

    async def tavily_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode())
        query = body["query"]
        if scenario == "NO_EVIDENCE":
            return httpx.Response(200, json={"query": query, "results": [], "response_time": 0.1})

        if "fact check" in query.lower() or "debunk" in query.lower() or "oppos" in query.lower():
            if scenario == "SUPPORTED":
                return httpx.Response(200, json={"query": query, "results": [], "response_time": 0.1})
            return httpx.Response(
                200,
                json={
                    "query": query,
                    "response_time": 0.15,
                    "results": [
                        {
                            "title": "WHO Official Fact Sheet",
                            "url": "https://www.who.int/fact-sheets/debunk-claim?utm_source=test",
                            "content": "Official evidence contradicting the viral claim.",
                            "published_date": "2026-07-10",
                        }
                    ],
                },
            )

        if scenario == "REFUTED":
            return httpx.Response(
                200,
                json={
                    "query": query,
                    "response_time": 0.12,
                    "results": [
                        {
                            "title": "Unverified Personal Blog",
                            "url": "http://medium.com/@random/unverified-claim",
                            "content": "Anecdotal blog post promoting the claim without clinical data.",
                            "published_date": "2018-01-05",
                        }
                    ],
                },
            )

        return httpx.Response(
            200,
            json={
                "query": query,
                "response_time": 0.15,
                "results": [
                    {
                        "title": "Peer-Reviewed Nature Clinical Study",
                        "url": "https://www.nature.com/articles/clinical-study-2026?utm_medium=web",
                        "content": "Controlled study demonstrating significant measurable benefit.",
                        "published_date": "2026-08-12",
                    }
                ],
            },
        )

    async def gemini_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode())
        system_parts = body.get("systemInstruction", {}).get("parts", [{}])
        system_text = system_parts[0].get("text", "")
        user_text = body["contents"][0]["parts"][0]["text"]

        if "Generate 2 concise" in user_text:
            if "CONTRADICT" in user_text:
                return _gemini_response_json({"queries": ["claim fact check debunk"]})
            return _gemini_response_json({"queries": ["claim clinical study evidence"]})

        if "PRO Researcher Agent" in system_text:
            if scenario == "REFUTED":
                return _gemini_response_json(
                    {
                        "findings_summary": "No convincing supporting evidence was found.",
                        "arguments": [],
                        "limitations": ["Only weak anecdotal blog found."],
                        "confidence": 0.1,
                        "insufficient_evidence": True,
                    }
                )
            return _gemini_response_json(
                {
                    "findings_summary": "Peer-reviewed study supports the claim.",
                    "arguments": [
                        {
                            "claim_text": "Controlled study confirms positive effect.",
                            "reasoning": "Nature study EVID-001 reports statistically significant improvement.",
                            "evidence_references": [
                                {"evidence_id": "EVID-001", "relevance_explanation": "Primary RCT."}
                            ],
                            "limitations": "Excerpt summary.",
                        }
                    ],
                    "limitations": [],
                    "confidence": 0.88,
                    "insufficient_evidence": False,
                }
            )

        if "CON Researcher Agent" in system_text:
            return _gemini_response_json(
                {
                    "findings_summary": "WHO fact sheet contradicts or qualifies the claim.",
                    "arguments": [
                        {
                            "claim_text": "Official health authority contradicts broad claim.",
                            "reasoning": "WHO guidance EVID-001 refutes or limits the statement.",
                            "evidence_references": [
                                {"evidence_id": "EVID-001", "relevance_explanation": "Official source."}
                            ],
                            "limitations": "Excerpt summary.",
                        }
                    ],
                    "limitations": [],
                    "confidence": 0.86 if scenario == "REFUTED" else 0.65,
                    "insufficient_evidence": False,
                }
            )

        if "Critical Analyst Agent" in system_text:
            return _gemini_response_json(
                {
                    "overall_assessment": f"Audit completed for {scenario} scenario.",
                    "source_quality_summary": "Evaluated source tiers and citations.",
                    "outdated_evidence_ids": [],
                    "weak_evidence_ids": [],
                    "logical_fallacies": [],
                    "unsupported_conclusions": [],
                    "citation_mismatches": [],
                    "uncertainty_notes": ["Snippet-level review."],
                    "asymmetry_assessment": "Evidence balance evaluated without false equivalence.",
                    "needs_followup_research": False,
                    "followup_queries": [],
                    "limitations": [],
                }
            )

        # Judge Agent
        evid_id = "EVID-002" if scenario == "REFUTED" else "EVID-001"
        return _gemini_response_json(
            {
                "verdict": scenario,
                "summary": f"E2E verdict determined as {scenario}.",
                "reasoning": f"Synthesized retrieved evidence and analyst observations for {scenario}.",
                "confidence": 0.9 if scenario in {"SUPPORTED", "REFUTED"} else 0.6,
                "limitations": ["Snippet-level synthesis."],
                "evidence_references": [
                    {"evidence_id": evid_id, "relevance_explanation": "Primary verified citation."}
                ],
                "supporting_evidence_ids": ["EVID-001"] if scenario in {"SUPPORTED", "MIXED"} else [],
                "opposing_evidence_ids": [evid_id] if scenario in {"REFUTED", "MIXED"} else [],
                "decisive_factors": ["Source credibility and alignment."],
            }
        )

    tavily_http = httpx.AsyncClient(transport=httpx.MockTransport(tavily_handler))
    gemini_http = httpx.AsyncClient(transport=httpx.MockTransport(gemini_handler))

    tavily_client = TavilyClient(api_key="test-tavily", max_retries=0, http_client=tavily_http)
    gemini_client = GeminiClient(api_key="test-gemini", max_retries=0, http_client=gemini_http)
    search_service = SearchService(tavily_client=tavily_client, cache_ttl_seconds=0)
    sv = SourceValidator()
    cs = CredibilityService()
    ep = EvidenceProcessor(source_validator=sv, credibility_service=cs)

    deps = WorkflowDependencies(
        pro_researcher=ProResearcherAgent(
            gemini_client=gemini_client,
            search_service=search_service,
            evidence_processor=ep,
            source_validator=sv,
            credibility_service=cs,
        ),
        con_researcher=ConResearcherAgent(
            gemini_client=gemini_client,
            search_service=search_service,
            evidence_processor=ep,
            source_validator=sv,
            credibility_service=cs,
        ),
        critical_analyst=CriticalAnalystAgent(
            gemini_client=gemini_client,
            search_service=search_service,
            evidence_processor=ep,
            source_validator=sv,
            credibility_service=cs,
        ),
        judge=JudgeAgent(
            gemini_client=gemini_client,
            search_service=search_service,
            evidence_processor=ep,
            source_validator=sv,
            credibility_service=cs,
        ),
        search_service=search_service,
        evidence_processor=ep,
        source_validator=sv,
        credibility_service=cs,
    )

    ws_manager = ConnectionManager()
    broadcaster = EventBroadcaster(manager=ws_manager)
    progress_service = ProgressService(broadcaster=broadcaster)
    service = InvestigationService(
        session_factory=TestingSession,
        workflow_dependencies=deps,
        progress_service=progress_service,
    )
    return service, ws_manager, (TestingSession, engine, tavily_http, gemini_http)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("scenario", "claim_text", "expected_verdict"),
    [
        ("SUPPORTED", "Regular aerobic exercise lowers resting blood pressure in adults.", "SUPPORTED"),
        ("REFUTED", "5G wireless towers transmit biological viruses between humans.", "REFUTED"),
        ("MIXED", "Moderate daily coffee intake prevents all cardiovascular diseases.", "MIXED"),
        ("NO_EVIDENCE", "Secret underground glaciers on Phobos power Martian storms.", "MIXED"),
    ],
)
async def test_end_to_end_verdict_scenarios(
    tmp_path: Path,
    scenario: str,
    claim_text: str,
    expected_verdict: str,
) -> None:
    service, ws_manager, (TestingSession, engine, tavily_http, gemini_http) = _build_e2e_service(
        tmp_path,
        scenario=scenario,
    )

    def _override_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _override_db
    app.dependency_overrides[get_investigation_service] = lambda: service

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            post_res = await client.post("/api/investigations", json={"claim": claim_text})
            assert post_res.status_code == 202
            inv_id = post_res.json()["investigation_id"]

            await service.wait_for_active_tasks()

            # 1. Verify REST persistence & verdict integrity
            get_res = await client.get(f"/api/investigations/{inv_id}")
            assert get_res.status_code == 200
            detail = get_res.json()
            assert detail["status"] == "COMPLETED"
            assert detail["verdict"] == expected_verdict

            if scenario == "NO_EVIDENCE":
                assert detail["evidence"] == []
                assert detail["report"]["judge_result"]["override_applied"] is True
            else:
                assert len(detail["evidence"]) >= 1
                for ev in detail["evidence"]:
                    assert "utm_" not in (ev["canonical_url"] or "")
                    assert ev["canonical_url"].startswith("https://")

            # 2. Verify WebSocket event sequence & monotonic progress
            events = ws_manager.get_buffered_events(inv_id)
            event_types = [e["event_type"] for e in events]
            progresses = [e["progress"] for e in events]
            assert event_types[0] == "investigation_started"
            assert event_types[-1] == "investigation_completed"
            assert progresses == sorted(progresses)
            assert progresses[-1] == 100
    finally:
        app.dependency_overrides.clear()
        await tavily_http.aclose()
        await gemini_http.aclose()
        engine.dispose()
