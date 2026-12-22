"""Unit tests for JudgeAgent across all 4 verdict categories and guardrails."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.agents.judge import JudgeAgent, _LLMJudgeOutput, _LLMJudgeRef
from app.core.exceptions import GeminiInvalidResponseException
from app.schemas.agent import AnalystReport, VerdictType
from app.schemas.ai import LLMResponse
from app.schemas.debate import AgentRole, DebateArgument, EvidenceReference
from app.schemas.evidence import (
    CredibilityLevel,
    CredibilityTier,
    EvidenceItem,
    EvidenceStance,
    SourceCategory,
    SourceMetadata,
)


def _sample_evidence(evid_id: str = "EVID-001") -> EvidenceItem:
    return EvidenceItem(
        evidence_id=evid_id,
        title="Official Report",
        url=f"https://www.cdc.gov/reports/{evid_id}",
        canonical_url=f"https://cdc.gov/reports/{evid_id}",
        publisher="CDC",
        publication_date="2026-07-01",
        retrieved_date="2026-12-22T04:00:00+00:00",
        snippet="Official evidence excerpt.",
        source_type=SourceCategory.GOVERNMENT,
        credibility_level=CredibilityLevel.HIGH,
        credibility_score=92,
        query="claim query",
        stance=EvidenceStance.SUPPORTING,
        source_metadata=SourceMetadata(
            domain="cdc.gov",
            publisher="CDC",
            category=SourceCategory.GOVERNMENT,
            credibility_tier=CredibilityTier.TIER_1,
            is_https=True,
            reputation_level="high",
            matched_rule="government_tld",
            explanation="Official government domain.",
        ),
    )


def _sample_analyst_report() -> AnalystReport:
    return AnalystReport(
        overall_assessment="Primary evidence is credible and recent.",
        source_quality_summary="High quality official reporting.",
        asymmetry_assessment="Supporting side is stronger.",
        needs_followup_research=False,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("verdict_enum", "confidence"),
    [
        (VerdictType.SUPPORTED, 0.88),
        (VerdictType.REFUTED, 0.84),
        (VerdictType.MIXED, 0.62),
        (VerdictType.INSUFFICIENT_EVIDENCE, 0.25),
    ],
)
async def test_judge_supports_all_four_verdict_categories(
    verdict_enum: VerdictType,
    confidence: float,
) -> None:
    gemini = AsyncMock()
    gemini.generate_structured.return_value = LLMResponse(
        text="{}",
        model="gemini-2.5-flash",
        data=_LLMJudgeOutput(
            verdict=verdict_enum,
            summary=f"Verdict summary for {verdict_enum.value}.",
            reasoning="Grounded in retrieved evidence and analyst observations.",
            confidence=confidence,
            limitations=["Excerpt-only review."],
            evidence_references=[
                _LLMJudgeRef(evidence_id="EVID-001", relevance_explanation="Primary source.")
            ],
            supporting_evidence_ids=["EVID-001"] if verdict_enum == VerdictType.SUPPORTED else [],
            opposing_evidence_ids=["EVID-001"] if verdict_enum == VerdictType.REFUTED else [],
            decisive_factors=["High-credibility Tier 1 source."],
        ),
    )

    judge = JudgeAgent(gemini_client=gemini)
    response = await judge.run(
        "Sample claim",
        [
            DebateArgument(
                argument_id="PRO-01",
                agent_role=AgentRole.PRO_RESEARCHER,
                stance=EvidenceStance.SUPPORTING,
                claim_text="Supported point",
                reasoning="Based on EVID-001",
                evidence_references=[
                    EvidenceReference(evidence_id="EVID-001", relevance_explanation="Direct.")
                ],
            )
        ],
        [],
        [_sample_evidence("EVID-001")],
        _sample_analyst_report(),
    )

    assert response.success is True
    assert response.data is not None
    assert response.data.verdict == verdict_enum
    assert response.data.override_applied is False
    assert response.data.evidence_references[0].source_url == "https://cdc.gov/reports/EVID-001"


@pytest.mark.asyncio
async def test_judge_overrides_when_all_citations_are_fabricated() -> None:
    gemini = AsyncMock()
    gemini.generate_structured.return_value = LLMResponse(
        text="{}",
        model="gemini-2.5-flash",
        data=_LLMJudgeOutput(
            verdict=VerdictType.SUPPORTED,
            summary="Claims support with bad ID.",
            reasoning="Hallucinated citation.",
            confidence=0.95,
            limitations=[],
            evidence_references=[
                _LLMJudgeRef(evidence_id="EVID-999", relevance_explanation="Made up.")
            ],
            supporting_evidence_ids=["EVID-999"],
            opposing_evidence_ids=[],
            decisive_factors=["Bad reference."],
        ),
    )

    judge = JudgeAgent(gemini_client=gemini)
    response = await judge.run("Claim", [], [], [_sample_evidence("EVID-001")])

    assert response.success is True
    assert response.data is not None
    assert response.data.verdict == VerdictType.INSUFFICIENT_EVIDENCE
    assert response.data.override_applied is True
    assert response.data.confidence <= 0.2
    assert response.data.evidence_references == []
    assert any("EVID-999" in w for w in response.warnings)


@pytest.mark.asyncio
async def test_judge_zero_evidence_short_circuits_to_insufficient() -> None:
    gemini = AsyncMock()
    judge = JudgeAgent(gemini_client=gemini)
    response = await judge.run("Claim with no evidence", [], [], [])

    assert response.success is True
    assert response.data is not None
    assert response.data.verdict == VerdictType.INSUFFICIENT_EVIDENCE
    assert response.data.override_applied is True
    assert response.data.confidence == 0.0
    gemini.generate_structured.assert_not_awaited()


@pytest.mark.asyncio
async def test_judge_handles_invalid_llm_output() -> None:
    gemini = AsyncMock()
    gemini.generate_structured.side_effect = GeminiInvalidResponseException("Invalid JSON")
    judge = JudgeAgent(gemini_client=gemini, max_validation_retries=0)
    response = await judge.run("Claim", [], [], [_sample_evidence("EVID-001")])

    assert response.success is False
    assert response.data is None
    assert "Invalid JSON" in (response.error or "")
