"""Comprehensive workflow tests for Phase 4 LangGraph orchestration."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock

import pytest

from app.graph import (
    InvestigationState,
    NodeStatus,
    WorkflowDependencies,
    WorkflowStatus,
    run_investigation,
)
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
from app.services.source_validator import SourceValidator


def _make_evidence(
    evidence_id: str,
    url: str,
    *,
    domain: str,
    title: str = "Source Title",
    snippet: str = "Detailed retrieved snippet explaining relevant study findings clearly.",
    stance: EvidenceStance = EvidenceStance.SUPPORTING,
    score: int = 86,
) -> EvidenceItem:
    return EvidenceItem(
        evidence_id=evidence_id,
        title=title,
        url=url,
        canonical_url=url,
        publisher=domain,
        publication_date="2026-06-01",
        retrieved_date="2026-12-22T04:00:00+00:00",
        snippet=snippet,
        source_type=SourceCategory.PEER_REVIEWED,
        credibility_level=CredibilityLevel.HIGH,
        credibility_score=score,
        query="claim query",
        stance=stance,
        source_metadata=SourceMetadata(
            domain=domain,
            publisher=domain,
            category=SourceCategory.PEER_REVIEWED,
            credibility_tier=CredibilityTier.TIER_1,
            is_https=True,
            reputation_level="high",
            matched_rule="test",
            explanation="test",
        ),
    )


def _make_research_output(
    role: AgentRole,
    stance: EvidenceStance,
    items: list[EvidenceItem],
    *,
    insufficient: bool = False,
) -> ResearchOutput:
    args: list[DebateArgument] = []
    if not insufficient and items:
        args.append(
            DebateArgument(
                argument_id="PRO-01" if role == AgentRole.PRO_RESEARCHER else "CON-01",
                agent_role=role,
                stance=stance,
                claim_text=f"Key {stance.value.lower()} point",
                reasoning="Grounded in retrieved item.",
                evidence_references=[
                    EvidenceReference(
                        evidence_id=items[0].evidence_id,
                        relevance_explanation="Direct evidence.",
                        source_url=items[0].canonical_url,
                    )
                ],
            )
        )
    return ResearchOutput(
        agent_role=role,
        stance=stance,
        supporting_arguments=args if role == AgentRole.PRO_RESEARCHER else [],
        opposing_arguments=args if role == AgentRole.CON_RESEARCHER else [],
        referenced_evidence=items,
        evidence_ids=[it.evidence_id for it in items],
        findings_summary="Summary text.",
        confidence=0.1 if insufficient else 0.85,
        confidence_level=ConfidenceLevel.VERY_LOW if insufficient else ConfidenceLevel.HIGH,
        insufficient_evidence=insufficient,
    )


def _build_deps(
    *,
    pro_mock: AsyncMock,
    con_mock: AsyncMock,
    analyst_mock: AsyncMock,
    judge_mock: AsyncMock,
    search_mock: AsyncMock | None = None,
) -> WorkflowDependencies:
    sv = SourceValidator()
    cs = CredibilityService()
    ep = EvidenceProcessor(source_validator=sv, credibility_service=cs)
    return WorkflowDependencies(
        pro_researcher=pro_mock,  # type: ignore[arg-type]
        con_researcher=con_mock,  # type: ignore[arg-type]
        critical_analyst=analyst_mock,  # type: ignore[arg-type]
        judge=judge_mock,  # type: ignore[arg-type]
        search_service=search_mock or AsyncMock(),  # type: ignore[arg-type]
        evidence_processor=ep,
        source_validator=sv,
        credibility_service=cs,
    )


def _make_analyst_response(*, needs_followup: bool = False, queries: list[str] | None = None) -> AgentResponse[AnalystReport]:
    return AgentResponse[AnalystReport](
        agent_role=AgentRole.CRITICAL_ANALYST,
        success=True,
        data=AnalystReport(
            overall_assessment="Audit complete.",
            source_quality_summary="High quality sources.",
            asymmetry_assessment="PRO stronger than CON.",
            needs_followup_research=needs_followup,
            followup_queries=queries or [],
        ),
    )


def _make_judge_response(verdict: VerdictType, confidence: float = 0.85) -> AgentResponse[JudgeVerdict]:
    return AgentResponse[JudgeVerdict](
        agent_role=AgentRole.JUDGE,
        success=True,
        model="gemini-2.5-flash",
        data=JudgeVerdict(
            verdict=verdict,
            summary=f"Final verdict: {verdict.value}.",
            reasoning="Weighed both sides and analyst audit.",
            confidence=confidence,
            confidence_level=ConfidenceLevel.HIGH if confidence >= 0.78 else ConfidenceLevel.MODERATE,
        ),
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("verdict", "confidence"),
    [
        (VerdictType.SUPPORTED, 0.89),
        (VerdictType.REFUTED, 0.86),
        (VerdictType.MIXED, 0.60),
        (VerdictType.INSUFFICIENT_EVIDENCE, 0.15),
    ],
)
async def test_workflow_all_four_verdict_categories(verdict: VerdictType, confidence: float) -> None:
    pro_ev = _make_evidence("EVID-001", "https://nature.com/study-a", domain="nature.com", title="Study A")
    con_ev = _make_evidence("EVID-001", "https://cdc.gov/report-b", domain="cdc.gov", title="Report B", stance=EvidenceStance.OPPOSING)

    pro = AsyncMock()
    pro.run.return_value = AgentResponse(
        agent_role=AgentRole.PRO_RESEARCHER,
        success=True,
        data=_make_research_output(AgentRole.PRO_RESEARCHER, EvidenceStance.SUPPORTING, [pro_ev]),
    )
    con = AsyncMock()
    con.run.return_value = AgentResponse(
        agent_role=AgentRole.CON_RESEARCHER,
        success=True,
        data=_make_research_output(AgentRole.CON_RESEARCHER, EvidenceStance.OPPOSING, [con_ev]),
    )
    analyst = AsyncMock()
    analyst.run.return_value = _make_analyst_response(needs_followup=False)
    judge = AsyncMock()
    judge.run.return_value = _make_judge_response(verdict, confidence)

    state = await run_investigation(
        "  “Viral   claim!!!”  — check this??  ",
        dependencies=_build_deps(pro_mock=pro, con_mock=con, analyst_mock=analyst, judge_mock=judge),
        retry_base_delay_seconds=0.0,
    )

    assert isinstance(state, InvestigationState)
    assert state.status == WorkflowStatus.COMPLETED
    assert state.progress == 100
    assert state.normalized_claim == '"Viral claim!" - check this?'
    assert state.judge_result is not None
    assert state.judge_result.verdict == verdict
    assert state.started_at is not None and state.finished_at is not None
    assert state.metadata.duration_ms is not None
    assert state.follow_up_count == 0
    assert len(state.deduplicated_evidence) == 2

    # Ensure collision-free global ID remapping occurred for PRO and CON EVID-001.
    pro_ref_id = state.support_research.supporting_arguments[0].evidence_references[0].evidence_id  # type: ignore[union-attr]
    con_ref_id = state.opposition_research.opposing_arguments[0].evidence_references[0].evidence_id  # type: ignore[union-attr]
    assert pro_ref_id == "EVID-001"
    assert con_ref_id == "EVID-002"
    assert analyst.run.await_count == 1
    assert judge.run.await_count == 1


@pytest.mark.asyncio
async def test_workflow_deduplicates_identical_sources_across_pro_and_con() -> None:
    shared_url = "https://who.int/report-shared"
    pro_ev = _make_evidence("EVID-001", shared_url, domain="who.int", title="Shared WHO Report")
    con_ev = _make_evidence(
        "EVID-001",
        "http://www.who.int/report-shared/?utm_source=social#frag",
        domain="who.int",
        title="Shared WHO Report",
        stance=EvidenceStance.OPPOSING,
    )

    pro = AsyncMock()
    pro.run.return_value = AgentResponse(
        agent_role=AgentRole.PRO_RESEARCHER,
        success=True,
        data=_make_research_output(AgentRole.PRO_RESEARCHER, EvidenceStance.SUPPORTING, [pro_ev]),
    )
    con = AsyncMock()
    con.run.return_value = AgentResponse(
        agent_role=AgentRole.CON_RESEARCHER,
        success=True,
        data=_make_research_output(AgentRole.CON_RESEARCHER, EvidenceStance.OPPOSING, [con_ev]),
    )
    analyst = AsyncMock()
    analyst.run.return_value = _make_analyst_response(needs_followup=False)
    judge = AsyncMock()
    judge.run.return_value = _make_judge_response(VerdictType.MIXED, 0.55)

    state = await run_investigation(
        "Claim referencing shared report",
        dependencies=_build_deps(pro_mock=pro, con_mock=con, analyst_mock=analyst, judge_mock=judge),
        retry_base_delay_seconds=0.0,
    )

    assert state.metadata.total_sources_raw == 2
    assert state.metadata.total_sources_unique == 1
    assert state.metadata.duplicate_count == 1
    # Both sides' citations remap cleanly to EVID-001.
    assert state.support_research.supporting_arguments[0].evidence_references[0].evidence_id == "EVID-001"  # type: ignore[union-attr]
    assert state.opposition_research.opposing_arguments[0].evidence_references[0].evidence_id == "EVID-001"  # type: ignore[union-attr]


@pytest.mark.asyncio
async def test_workflow_analyst_followup_runs_strictly_once() -> None:
    pro_ev = _make_evidence("EVID-001", "https://nature.com/study-1", domain="nature.com", title="Initial Study")
    pro = AsyncMock()
    pro.run.return_value = AgentResponse(
        agent_role=AgentRole.PRO_RESEARCHER,
        success=True,
        data=_make_research_output(AgentRole.PRO_RESEARCHER, EvidenceStance.SUPPORTING, [pro_ev]),
    )
    con = AsyncMock()
    con.run.return_value = AgentResponse(
        agent_role=AgentRole.CON_RESEARCHER,
        success=True,
        data=_make_research_output(AgentRole.CON_RESEARCHER, EvidenceStance.OPPOSING, [], insufficient=True),
    )

    # Analyst keeps requesting follow-up on both passes — router MUST stop after 1 loop!
    analyst = AsyncMock()
    analyst.run.side_effect = [
        _make_analyst_response(needs_followup=True, queries=["systematic review claim"]),
        _make_analyst_response(needs_followup=True, queries=["should never run again"]),
    ]

    search = AsyncMock()
    search.search_many.return_value = [
        SearchResponse(
            query="systematic review claim",
            retrieved_at="2026-12-22T04:00:00+00:00",
            results=[
                SearchResult(
                    title="Follow-up Systematic Review",
                    url="https://thelancet.com/review-2026",
                    content="New systematic review addressing the analyst's evidence gap.",
                    published_date="2026-09-01",
                    query="systematic review claim",
                )
            ],
            total_results=1,
        )
    ]

    judge = AsyncMock()
    judge.run.return_value = _make_judge_response(VerdictType.SUPPORTED, 0.88)

    state = await run_investigation(
        "Claim needing follow-up research",
        dependencies=_build_deps(
            pro_mock=pro,
            con_mock=con,
            analyst_mock=analyst,
            judge_mock=judge,
            search_mock=search,
        ),
        max_follow_up_rounds=1,
        retry_base_delay_seconds=0.0,
    )

    assert state.status == WorkflowStatus.COMPLETED
    assert state.follow_up_count == 1
    assert search.search_many.await_count == 1
    assert analyst.run.await_count == 2
    assert len(state.deduplicated_evidence) == 2
    assert state.metadata.targeted_queries_run == ["systematic review claim"]


@pytest.mark.asyncio
async def test_workflow_executes_pro_and_con_in_parallel() -> None:
    both_started = asyncio.Event()
    started_count = 0

    async def slow_pro(_claim: str):
        nonlocal started_count
        started_count += 1
        if started_count == 2:
            both_started.set()
        await asyncio.wait_for(both_started.wait(), timeout=1.0)
        return AgentResponse(
            agent_role=AgentRole.PRO_RESEARCHER,
            success=True,
            data=_make_research_output(AgentRole.PRO_RESEARCHER, EvidenceStance.SUPPORTING, [], insufficient=True),
        )

    async def slow_con(_claim: str):
        nonlocal started_count
        started_count += 1
        if started_count == 2:
            both_started.set()
        await asyncio.wait_for(both_started.wait(), timeout=1.0)
        return AgentResponse(
            agent_role=AgentRole.CON_RESEARCHER,
            success=True,
            data=_make_research_output(AgentRole.CON_RESEARCHER, EvidenceStance.OPPOSING, [], insufficient=True),
        )

    pro = AsyncMock()
    pro.run.side_effect = slow_pro
    con = AsyncMock()
    con.run.side_effect = slow_con
    analyst = AsyncMock()
    analyst.run.return_value = _make_analyst_response()
    judge = AsyncMock()
    judge.run.return_value = _make_judge_response(VerdictType.INSUFFICIENT_EVIDENCE, 0.1)

    state = await run_investigation(
        "Parallelism test claim",
        dependencies=_build_deps(pro_mock=pro, con_mock=con, analyst_mock=analyst, judge_mock=judge),
        retry_base_delay_seconds=0.0,
    )

    assert state.status == WorkflowStatus.COMPLETED
    assert both_started.is_set()


@pytest.mark.asyncio
async def test_workflow_retries_only_failing_node_not_entire_graph() -> None:
    pro_ev = _make_evidence("EVID-001", "https://nature.com/study", domain="nature.com")
    pro = AsyncMock()
    pro.run.return_value = AgentResponse(
        agent_role=AgentRole.PRO_RESEARCHER,
        success=True,
        data=_make_research_output(AgentRole.PRO_RESEARCHER, EvidenceStance.SUPPORTING, [pro_ev]),
    )

    con = AsyncMock()
    con.run.side_effect = [
        RuntimeError("Transient CON failure"),
        AgentResponse(
            agent_role=AgentRole.CON_RESEARCHER,
            success=True,
            data=_make_research_output(AgentRole.CON_RESEARCHER, EvidenceStance.OPPOSING, [], insufficient=True),
        ),
    ]
    analyst = AsyncMock()
    analyst.run.return_value = _make_analyst_response()
    judge = AsyncMock()
    judge.run.return_value = _make_judge_response(VerdictType.SUPPORTED, 0.8)

    state = await run_investigation(
        "Retry isolation test",
        dependencies=_build_deps(pro_mock=pro, con_mock=con, analyst_mock=analyst, judge_mock=judge),
        node_max_retries=1,
        retry_base_delay_seconds=0.0,
    )

    assert state.status == WorkflowStatus.COMPLETED
    assert pro.run.await_count == 1  # PRO was NOT restarted!
    assert con.run.await_count == 2  # Only CON retried!
    assert any(err.node_name == "con_researcher" for err in state.errors)


@pytest.mark.asyncio
async def test_workflow_continues_degraded_when_one_researcher_fails_permanently() -> None:
    pro_ev = _make_evidence("EVID-001", "https://cdc.gov/doc", domain="cdc.gov")
    pro = AsyncMock()
    pro.run.return_value = AgentResponse(
        agent_role=AgentRole.PRO_RESEARCHER,
        success=True,
        data=_make_research_output(AgentRole.PRO_RESEARCHER, EvidenceStance.SUPPORTING, [pro_ev]),
    )
    con = AsyncMock()
    con.run.side_effect = RuntimeError("CON down")
    analyst = AsyncMock()
    analyst.run.return_value = _make_analyst_response()
    judge = AsyncMock()
    judge.run.return_value = _make_judge_response(VerdictType.SUPPORTED, 0.65)

    state = await run_investigation(
        "Partial failure test",
        dependencies=_build_deps(pro_mock=pro, con_mock=con, analyst_mock=analyst, judge_mock=judge),
        node_max_retries=1,
        retry_base_delay_seconds=0.0,
    )

    assert state.status == WorkflowStatus.COMPLETED
    assert state.support_research is not None
    assert state.opposition_research is None
    assert any(log.status == NodeStatus.DEGRADED and log.node_name == "parallel_research" for log in state.logs)


@pytest.mark.asyncio
async def test_workflow_invalid_judge_output_triggers_safe_fallback() -> None:
    pro = AsyncMock()
    pro.run.return_value = AgentResponse(
        agent_role=AgentRole.PRO_RESEARCHER,
        success=True,
        data=_make_research_output(AgentRole.PRO_RESEARCHER, EvidenceStance.SUPPORTING, [], insufficient=True),
    )
    con = AsyncMock()
    con.run.return_value = AgentResponse(
        agent_role=AgentRole.CON_RESEARCHER,
        success=True,
        data=_make_research_output(AgentRole.CON_RESEARCHER, EvidenceStance.OPPOSING, [], insufficient=True),
    )
    analyst = AsyncMock()
    analyst.run.return_value = _make_analyst_response()
    judge = AsyncMock()
    judge.run.return_value = AgentResponse(
        agent_role=AgentRole.JUDGE,
        success=False,
        error="Invalid JSON schema from Gemini",
    )

    state = await run_investigation(
        "Invalid judge output test",
        dependencies=_build_deps(pro_mock=pro, con_mock=con, analyst_mock=analyst, judge_mock=judge),
        node_max_retries=1,
        retry_base_delay_seconds=0.0,
    )

    assert state.status == WorkflowStatus.COMPLETED
    assert state.judge_result is not None
    assert state.judge_result.verdict == VerdictType.INSUFFICIENT_EVIDENCE
    assert state.judge_result.override_applied is True
    assert state.metadata.judge_override_applied is True
    assert judge.run.await_count == 2
    assert any(err.node_name == "judge" for err in state.errors)


@pytest.mark.asyncio
async def test_workflow_empty_claim_fails_cleanly_at_normalize() -> None:
    pro = AsyncMock()
    con = AsyncMock()
    analyst = AsyncMock()
    judge = AsyncMock()

    state = await run_investigation(
        "     ",
        dependencies=_build_deps(pro_mock=pro, con_mock=con, analyst_mock=analyst, judge_mock=judge),
        retry_base_delay_seconds=0.0,
    )

    assert state.status == WorkflowStatus.FAILED
    assert state.progress == 100
    assert any(err.node_name == "normalize_claim" for err in state.errors)
    pro.run.assert_not_awaited()
    con.run.assert_not_awaited()
    analyst.run.assert_not_awaited()
    judge.run.assert_not_awaited()
