"""Tests for Phase 7 WebSocket connection manager, broadcaster, route, and ProgressService."""

from __future__ import annotations

import uuid
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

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
from app.schemas.search import SearchResponse, SearchResult
from app.services.credibility_service import CredibilityService
from app.services.evidence_processor import EvidenceProcessor
from app.services.progress_service import ProgressService
from app.services.source_validator import SourceValidator
from app.websocket.broadcaster import EventBroadcaster
from app.websocket.events import WebSocketEvent, WebSocketEventType
from app.websocket.manager import ConnectionManager


def test_websocket_rejects_invalid_uuid() -> None:
    client = TestClient(app)
    with pytest.raises(WebSocketDisconnect) as exc_info:
        with client.websocket_connect("/ws/investigations/not-a-uuid"):
            pass
    assert exc_info.value.code == 1008


def test_websocket_connect_multiple_viewers_heartbeat_and_cleanup() -> None:
    inv_id = str(uuid.uuid4())
    client = TestClient(app)

    with client.websocket_connect(f"/ws/investigations/{inv_id}") as ws1:
        with client.websocket_connect(f"/ws/investigations/{inv_id}") as ws2:
            ws1.send_text("ping")
            hb1 = ws1.receive_json()
            assert hb1["event_type"] == "heartbeat"
            assert hb1["investigation_id"] == inv_id

            ws2.send_text("ping")
            hb2 = ws2.receive_json()
            assert hb2["event_type"] == "heartbeat"


@pytest.mark.asyncio
async def test_connection_manager_broadcast_replay_and_dead_socket_cleanup() -> None:
    manager = ConnectionManager()
    inv_id = str(uuid.uuid4())

    ws_live = AsyncMock()
    ws_dead = AsyncMock()
    ws_dead.send_json.side_effect = RuntimeError("Socket broken")

    await manager.connect(inv_id, ws_live, replay_history=False)
    await manager.connect(inv_id, ws_dead, replay_history=False)
    assert manager.get_viewer_count(inv_id) == 2

    ev = WebSocketEvent(
        event_type=WebSocketEventType.AGENT_STARTED,
        investigation_id=inv_id,
        agent="PRO_RESEARCHER",
        status="RUNNING",
        message="PRO Researcher started.",
        progress=15,
    )
    delivered = await manager.broadcast(ev)
    assert delivered == 1
    assert manager.get_viewer_count(inv_id) == 1
    ws_live.send_json.assert_awaited_once()

    # Late-joining client receives buffered replay automatically.
    ws_late = AsyncMock()
    await manager.connect(inv_id, ws_late, replay_history=True)
    ws_late.send_json.assert_awaited_once()
    replayed = ws_late.send_json.call_args.args[0]
    assert replayed["event_type"] == "agent_started"


@pytest.mark.asyncio
async def test_broadcaster_low_priority_batching() -> None:
    manager = ConnectionManager()
    broadcaster = EventBroadcaster(manager=manager)
    inv_id = str(uuid.uuid4())

    ws = AsyncMock()
    await manager.connect(inv_id, ws, replay_history=False)

    broadcaster.queue_low_priority(
        event_type=WebSocketEventType.AGENT_PROGRESS,
        investigation_id=inv_id,
        agent="PRO_RESEARCHER",
        status="RUNNING",
        message="Query 1 complete",
        progress=18,
        payload={"query": "q1"},
    )
    broadcaster.queue_low_priority(
        event_type=WebSocketEventType.AGENT_PROGRESS,
        investigation_id=inv_id,
        agent="PRO_RESEARCHER",
        status="RUNNING",
        message="Query 2 complete",
        progress=20,
        payload={"query": "q2"},
    )
    ws.send_json.assert_not_awaited()

    delivered = await broadcaster.flush_low_priority(inv_id)
    assert delivered == 1
    sent = ws.send_json.call_args.args[0]
    assert sent["payload"]["batched_count"] == 2
    assert "batched updates" in sent["message"]


@pytest.mark.asyncio
async def test_progress_service_streams_ordered_events_through_langgraph() -> None:
    inv_id = str(uuid.uuid4())
    manager = ConnectionManager()
    broadcaster = EventBroadcaster(manager=manager)
    progress_service = ProgressService(broadcaster=broadcaster)

    ws = AsyncMock()
    await manager.connect(inv_id, ws, replay_history=False)

    pro_ev = EvidenceItem(
        evidence_id="EVID-001",
        title="WHO Guidance",
        url="https://www.who.int/guidance-1",
        canonical_url="https://who.int/guidance-1",
        publisher="World Health Organization",
        publication_date="2026-06-01",
        retrieved_date="2026-12-22T04:00:00+00:00",
        snippet="Official guidance.",
        source_type=SourceCategory.ORGANIZATION,
        credibility_level=CredibilityLevel.HIGH,
        credibility_score=90,
        query="q1",
        stance=EvidenceStance.SUPPORTING,
        source_metadata=SourceMetadata(
            domain="who.int",
            publisher="World Health Organization",
            category=SourceCategory.ORGANIZATION,
            credibility_tier=CredibilityTier.TIER_1,
            is_https=True,
            reputation_level="high",
            matched_rule="reputable_organization",
            explanation="WHO domain.",
        ),
    )
    con_ev = pro_ev.model_copy(
        update={
            "url": "https://www.reuters.com/context-1",
            "canonical_url": "https://reuters.com/context-1",
            "publisher": "Reuters",
            "stance": EvidenceStance.OPPOSING,
        }
    )

    pro = AsyncMock()
    pro.run.return_value = AgentResponse(
        agent_role=AgentRole.PRO_RESEARCHER,
        success=True,
        duration_ms=120.0,
        retrieved_evidence=[pro_ev],
        data=ResearchOutput(
            agent_role=AgentRole.PRO_RESEARCHER,
            stance=EvidenceStance.SUPPORTING,
            supporting_arguments=[
                DebateArgument(
                    argument_id="PRO-01",
                    agent_role=AgentRole.PRO_RESEARCHER,
                    stance=EvidenceStance.SUPPORTING,
                    claim_text="Supported point",
                    reasoning="Backed by WHO.",
                    evidence_references=[
                        EvidenceReference(
                            evidence_id="EVID-001",
                            relevance_explanation="Primary",
                            source_url=pro_ev.canonical_url,
                        )
                    ],
                )
            ],
            referenced_evidence=[pro_ev],
            evidence_ids=["EVID-001"],
            findings_summary="Supported.",
            confidence=0.88,
            confidence_level=ConfidenceLevel.HIGH,
        ),
    )

    con = AsyncMock()
    con.run.return_value = AgentResponse(
        agent_role=AgentRole.CON_RESEARCHER,
        success=True,
        duration_ms=140.0,
        retrieved_evidence=[con_ev],
        data=ResearchOutput(
            agent_role=AgentRole.CON_RESEARCHER,
            stance=EvidenceStance.OPPOSING,
            opposing_arguments=[],
            referenced_evidence=[con_ev],
            evidence_ids=["EVID-001"],
            findings_summary="Minor context note.",
            confidence=0.3,
            confidence_level=ConfidenceLevel.LOW,
        ),
    )

    analyst = AsyncMock()
    analyst.run.side_effect = [
        AgentResponse(
            agent_role=AgentRole.CRITICAL_ANALYST,
            success=True,
            duration_ms=95.0,
            data=AnalystReport(
                overall_assessment="Need 1 gap query.",
                source_quality_summary="High quality.",
                asymmetry_assessment="PRO stronger.",
                needs_followup_research=True,
                followup_queries=["additional systematic review"],
            ),
        ),
        AgentResponse(
            agent_role=AgentRole.CRITICAL_ANALYST,
            success=True,
            duration_ms=80.0,
            data=AnalystReport(
                overall_assessment="Gap closed.",
                source_quality_summary="High quality.",
                asymmetry_assessment="PRO stronger.",
                needs_followup_research=False,
            ),
        ),
    ]

    search = AsyncMock()
    search.search_many.return_value = [
        SearchResponse(
            query="additional systematic review",
            retrieved_at="2026-12-22T04:01:00+00:00",
            results=[
                SearchResult(
                    title="Follow-up Lancet Review",
                    url="https://thelancet.com/review-1",
                    content="Confirms primary finding.",
                    published_date="2026-08-01",
                    query="additional systematic review",
                )
            ],
            total_results=1,
        )
    ]

    judge = AsyncMock()
    judge.run.return_value = AgentResponse(
        agent_role=AgentRole.JUDGE,
        success=True,
        duration_ms=110.0,
        data=JudgeVerdict(
            verdict=VerdictType.SUPPORTED,
            summary="Claim is supported.",
            reasoning="Confirmed by WHO and Lancet.",
            confidence=0.91,
            confidence_level=ConfidenceLevel.HIGH,
        ),
    )

    sv = SourceValidator()
    cs = CredibilityService()
    ep = EvidenceProcessor(source_validator=sv, credibility_service=cs)
    deps = WorkflowDependencies(
        pro_researcher=pro,  # type: ignore[arg-type]
        con_researcher=con,  # type: ignore[arg-type]
        critical_analyst=analyst,  # type: ignore[arg-type]
        judge=judge,  # type: ignore[arg-type]
        search_service=search,  # type: ignore[arg-type]
        evidence_processor=ep,
        source_validator=sv,
        credibility_service=cs,
    )

    state = await progress_service.execute_with_progress(
        "Regular exercise lowers blood pressure.",
        investigation_id=inv_id,
        dependencies=deps,
        retry_base_delay_seconds=0.0,
    )
    await progress_service.publish_completed(state)

    sent_events = [call.args[0] for call in ws.send_json.call_args_list]
    event_types = [ev["event_type"] for ev in sent_events]
    progress_values = [ev["progress"] for ev in sent_events]

    # Verify non-decreasing monotonic progress ending at 100.
    assert progress_values == sorted(progress_values)
    assert progress_values[0] >= 5
    assert progress_values[-1] == 100

    # Verify authentic event lifecycle ordering.
    assert event_types[0] == "investigation_started"
    assert event_types[1] == "claim_normalized"
    assert "agent_started" in event_types
    assert "evidence_found" in event_types
    assert "agent_completed" in event_types
    assert "evidence_processed" in event_types
    assert "evidence_deduplicated" in event_types
    assert "analyst_started" in event_types
    assert "analyst_completed" in event_types
    assert "follow_up_started" in event_types
    assert "follow_up_completed" in event_types
    assert "judge_started" in event_types
    assert "judge_completed" in event_types
    assert event_types[-1] == "investigation_completed"
