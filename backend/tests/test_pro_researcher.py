"""Unit tests for ProResearcherAgent using mocked GeminiClient and SearchService."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.agents.prompts import PRO_INSUFFICIENT_MESSAGE
from app.agents.pro_researcher import (
    ProResearcherAgent,
    _LLMResearchArgument,
    _LLMResearchRef,
    _LLMResearchResult,
    _SearchQueryPlan,
)
from app.core.exceptions import GeminiInvalidResponseException
from app.schemas.ai import LLMResponse
from app.schemas.debate import AgentRole
from app.schemas.evidence import EvidenceStance
from app.schemas.search import SearchResponse, SearchResult


def _mock_search_response(query: str) -> SearchResponse:
    return SearchResponse(
        query=query,
        retrieved_at="2026-12-22T04:00:00+00:00",
        results=[
            SearchResult(
                title="Peer-Reviewed Exercise Study",
                url="https://www.nature.com/articles/exercise-bp?utm_source=test",
                content="Randomized controlled trial shows regular aerobic exercise lowers systolic BP.",
                published_date="2026-06-01",
                query=query,
            ),
            SearchResult(
                title="Duplicate Exercise Listing",
                url="http://www.nature.com/articles/exercise-bp/#top",
                content="Duplicate snippet.",
                published_date="2026-06-01",
                query=query,
            ),
        ],
        total_results=2,
    )


@pytest.mark.asyncio
async def test_pro_researcher_returns_grounded_arguments_and_separates_evidence() -> None:
    gemini = AsyncMock()
    gemini.generate_structured.side_effect = [
        LLMResponse(
            text="{}",
            model="gemini-2.5-flash",
            data=_SearchQueryPlan(queries=["exercise blood pressure RCT"]),
        ),
        LLMResponse(
            text="{}",
            model="gemini-2.5-flash",
            data=_LLMResearchResult(
                findings_summary="A recent trial supports blood pressure reduction.",
                arguments=[
                    _LLMResearchArgument(
                        claim_text="Aerobic exercise reduces systolic blood pressure.",
                        reasoning="The cited Nature RCT excerpt directly reports lower systolic BP.",
                        evidence_references=[
                            _LLMResearchRef(
                                evidence_id="EVID-001",
                                relevance_explanation="Direct RCT evidence.",
                            )
                        ],
                        limitations="Snippet only; exact sample size not shown.",
                    )
                ],
                limitations=["Based on retrieved search excerpt."],
                confidence=0.82,
                insufficient_evidence=False,
            ),
        ),
    ]

    search_service = AsyncMock()
    search_service.search_many.return_value = [_mock_search_response("exercise blood pressure RCT")]

    agent = ProResearcherAgent(gemini_client=gemini, search_service=search_service)
    response = await agent.run("Regular exercise lowers blood pressure.")

    assert response.success is True
    assert response.agent_role == AgentRole.PRO_RESEARCHER
    assert response.data is not None
    assert response.data.insufficient_evidence is False
    assert response.data.duplicate_count == 1
    assert len(response.data.supporting_arguments) == 1
    arg = response.data.supporting_arguments[0]
    assert arg.argument_id == "PRO-01"
    assert arg.stance == EvidenceStance.SUPPORTING
    assert arg.evidence_references[0].evidence_id == "EVID-001"
    assert arg.evidence_references[0].source_url == "https://nature.com/articles/exercise-bp"
    assert len(response.retrieved_evidence) == 2


@pytest.mark.asyncio
async def test_pro_researcher_strips_fabricated_citations_and_falls_back_to_insufficient() -> None:
    gemini = AsyncMock()
    gemini.generate_structured.side_effect = [
        LLMResponse(
            text="{}",
            model="gemini-2.5-flash",
            data=_LLMResearchResult(
                findings_summary="Claim supported.",
                arguments=[
                    _LLMResearchArgument(
                        claim_text="Unsupported claim.",
                        reasoning="Cites nonexistent source.",
                        evidence_references=[
                            _LLMResearchRef(
                                evidence_id="EVID-999",
                                relevance_explanation="Fabricated citation.",
                            )
                        ],
                    )
                ],
                confidence=0.9,
                insufficient_evidence=False,
            ),
        )
    ]

    search_service = AsyncMock()
    search_service.search_many.return_value = [_mock_search_response("test")]

    agent = ProResearcherAgent(gemini_client=gemini, search_service=search_service)
    response = await agent.run("Test claim", queries=["test"])

    assert response.success is True
    assert response.data is not None
    assert response.data.insufficient_evidence is True
    assert response.data.findings_summary == PRO_INSUFFICIENT_MESSAGE
    assert response.data.supporting_arguments == []
    assert any("EVID-999" in w for w in response.warnings)


@pytest.mark.asyncio
async def test_pro_researcher_zero_search_results_returns_exact_message() -> None:
    gemini = AsyncMock()
    search_service = AsyncMock()
    search_service.search_many.return_value = [
        SearchResponse(query="obscure rumor", results=[], total_results=0)
    ]

    agent = ProResearcherAgent(gemini_client=gemini, search_service=search_service)
    response = await agent.run("Obscure unverifiable claim", queries=["obscure rumor"])

    assert response.success is True
    assert response.data is not None
    assert response.data.insufficient_evidence is True
    assert response.data.findings_summary == PRO_INSUFFICIENT_MESSAGE
    assert response.data.confidence == 0.0
    gemini.generate_structured.assert_not_awaited()


@pytest.mark.asyncio
async def test_pro_researcher_handles_invalid_llm_output_gracefully() -> None:
    gemini = AsyncMock()
    gemini.generate_structured.side_effect = GeminiInvalidResponseException("Malformed JSON")
    search_service = AsyncMock()
    search_service.search_many.return_value = [_mock_search_response("test")]

    agent = ProResearcherAgent(
        gemini_client=gemini,
        search_service=search_service,
        max_validation_retries=1,
    )
    response = await agent.run("Test claim", queries=["test"])

    assert response.success is False
    assert response.data is None
    assert "Malformed JSON" in (response.error or "")
    assert gemini.generate_structured.await_count == 2
