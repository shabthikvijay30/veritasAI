"""Unit tests for CriticalAnalystAgent (deterministic pre-audit + mocked Gemini)."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock

import pytest

from app.agents.critical_analyst import CriticalAnalystAgent, _LLMAnalystOutput
from app.core.exceptions import GeminiInvalidResponseException
from app.schemas.agent import AnalystIssue, IssueSeverity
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

REF_NOW = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)


def _make_evidence(
    evidence_id: str,
    domain: str,
    *,
    score: int = 85,
    level: CredibilityLevel = CredibilityLevel.HIGH,
    pub_date: str | None = "2026-05-01",
    is_duplicate: bool = False,
    duplicate_of: str | None = None,
) -> EvidenceItem:
    return EvidenceItem(
        evidence_id=evidence_id,
        title=f"Title {evidence_id}",
        url=f"https://{domain}/article/{evidence_id}",
        canonical_url=f"https://{domain}/article/{evidence_id}",
        publisher=domain,
        publication_date=pub_date,
        retrieved_date="2026-12-22T04:00:00+00:00",
        snippet="Retrieved excerpt text.",
        source_type=SourceCategory.NEWS if score >= 50 else SourceCategory.PERSONAL_BLOG,
        credibility_level=level,
        credibility_score=score,
        query="q",
        stance=EvidenceStance.SUPPORTING,
        is_duplicate=is_duplicate,
        duplicate_of=duplicate_of,
        source_metadata=SourceMetadata(
            domain=domain,
            publisher=domain,
            category=SourceCategory.NEWS if score >= 50 else SourceCategory.PERSONAL_BLOG,
            credibility_tier=CredibilityTier.TIER_2 if score >= 50 else CredibilityTier.TIER_4,
            is_https=True,
            reputation_level="high" if score >= 50 else "low",
            matched_rule="test",
            explanation="test",
        ),
    )


@pytest.mark.asyncio
async def test_analyst_detects_duplicates_domains_outdated_weak_and_unsupported_citations() -> None:
    evidence = [
        _make_evidence("EVID-001", "reuters.com", score=86, pub_date="2026-05-01"),
        _make_evidence("EVID-002", "reuters.com", score=84, pub_date="2026-06-01"),
        _make_evidence(
            "EVID-001-DUP1",
            "reuters.com",
            score=86,
            pub_date="2026-05-01",
            is_duplicate=True,
            duplicate_of="EVID-001",
        ),
        _make_evidence(
            "EVID-003",
            "oldblog.medium.com",
            score=22,
            level=CredibilityLevel.VERY_LOW,
            pub_date="2015-01-01",
        ),
    ]
    pro_args = [
        DebateArgument(
            argument_id="PRO-01",
            agent_role=AgentRole.PRO_RESEARCHER,
            stance=EvidenceStance.SUPPORTING,
            claim_text="Claim A",
            reasoning="Uses nonexistent citation.",
            evidence_references=[
                EvidenceReference(evidence_id="EVID-999", relevance_explanation="bad")
            ],
        )
    ]
    con_args = [
        DebateArgument(
            argument_id="CON-01",
            agent_role=AgentRole.CON_RESEARCHER,
            stance=EvidenceStance.OPPOSING,
            claim_text="Claim B",
            reasoning="Missing citation list.",
            evidence_references=[],
        )
    ]

    gemini = AsyncMock()
    gemini.generate_structured.return_value = LLMResponse(
        text="{}",
        model="gemini-2.5-flash",
        data=_LLMAnalystOutput(
            overall_assessment="Strong asymmetry favoring newer Reuters sources over old blog.",
            source_quality_summary="Mixed source quality.",
            outdated_evidence_ids=["EVID-003", "EVID-FAKE"],
            weak_evidence_ids=["EVID-003"],
            logical_fallacies=[
                AnalystIssue(
                    issue_type="false_equivalence",
                    severity=IssueSeverity.HIGH,
                    description="Treats a 2015 blog post as equal to 2026 Reuters reporting.",
                    related_evidence_ids=["EVID-003", "EVID-FAKE"],
                    related_argument_ids=["PRO-01"],
                )
            ],
            unsupported_conclusions=[],
            citation_mismatches=[],
            uncertainty_notes=["Snippet-only evidence."],
            asymmetry_assessment="PRO has stronger domain sources than CON.",
            needs_followup_research=True,
            followup_queries=["independent peer reviewed study"],
            limitations=["Limited to 3 unique sources."],
        ),
    )

    analyst = CriticalAnalystAgent(gemini_client=gemini)
    response = await analyst.run(
        "Test viral claim",
        pro_args,
        con_args,
        evidence,
        reference_time=REF_NOW,
    )

    assert response.success is True
    report = response.data
    assert report is not None
    assert report.duplicate_evidence_ids == ["EVID-001-DUP1"]
    assert "reuters.com" in report.duplicate_domains
    assert report.duplicate_domains["reuters.com"] == ["EVID-001", "EVID-002"]
    assert "EVID-003" in report.outdated_evidence_ids
    assert "EVID-003" in report.weak_evidence_ids
    assert "EVID-FAKE" not in report.outdated_evidence_ids
    assert report.needs_followup_research is True
    assert len(report.citation_mismatches) == 2
    issue_types = {i.issue_type for i in report.citation_mismatches}
    assert issue_types == {"unsupported_citation", "missing_citation"}
    assert "EVID-FAKE" not in report.logical_fallacies[0].related_evidence_ids
    assert any("EVID-FAKE" in w for w in response.warnings)


@pytest.mark.asyncio
async def test_analyst_handles_invalid_llm_output() -> None:
    gemini = AsyncMock()
    gemini.generate_structured.side_effect = GeminiInvalidResponseException("Bad schema")
    analyst = CriticalAnalystAgent(gemini_client=gemini, max_validation_retries=0)

    response = await analyst.run(
        "Test claim",
        [],
        [],
        [_make_evidence("EVID-001", "reuters.com")],
        reference_time=REF_NOW,
    )
    assert response.success is False
    assert "Bad schema" in (response.error or "")
