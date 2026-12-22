"""Unit tests for ConResearcherAgent using mocked GeminiClient and SearchService."""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest

from app.agents.con_researcher import (
    ConResearcherAgent,
    _LLMResearchArgument,
    _LLMResearchRef,
    _LLMResearchResult,
)
from app.agents.prompts import CON_INSUFFICIENT_MESSAGE
from app.schemas.ai import LLMResponse
from app.schemas.debate import AgentRole
from app.schemas.evidence import EvidenceStance
from app.schemas.search import SearchResponse, SearchResult


@pytest.mark.asyncio
async def test_con_researcher_returns_opposing_arguments() -> None:
    gemini = AsyncMock()
    gemini.generate_structured.return_value = LLMResponse(
        text="{}",
        model="gemini-2.5-flash",
        data=_LLMResearchResult(
            findings_summary="Official WHO guidance refutes the viral claim.",
            arguments=[
                _LLMResearchArgument(
                    claim_text="Viruses cannot travel on radio waves.",
                    reasoning="WHO explicitly states radio waves do not transmit biological pathogens.",
                    evidence_references=[
                        _LLMResearchRef(
                            evidence_id="EVID-001",
                            relevance_explanation="Direct refutation from WHO.",
                        )
                    ],
                )
            ],
            limitations=["Summary snippet only."],
            confidence=0.91,
            insufficient_evidence=False,
        ),
    )

    search_service = AsyncMock()
    search_service.search_many.return_value = [
        SearchResponse(
            query="5G viruses fact check",
            retrieved_at="2026-12-22T04:00:00+00:00",
            results=[
                SearchResult(
                    title="WHO Mythbusters: 5G",
                    url="https://www.who.int/emergencies/diseases/novel-coronavirus-2019/advice-for-public/myth-busters",
                    content="Viruses cannot travel on radio waves or mobile networks.",
                    published_date="2025-02-01",
                    query="5G viruses fact check",
                )
            ],
            total_results=1,
        )
    ]

    agent = ConResearcherAgent(gemini_client=gemini, search_service=search_service)
    response = await agent.run("5G towers spread viruses.", queries=["5G viruses fact check"])

    assert response.success is True
    assert response.agent_role == AgentRole.CON_RESEARCHER
    assert response.data is not None
    assert response.data.stance == EvidenceStance.OPPOSING
    assert len(response.data.opposing_arguments) == 1
    assert response.data.opposing_arguments[0].argument_id == "CON-01"
    assert response.data.evidence_ids == ["EVID-001"]
    assert response.data.opposing_arguments[0].evidence_references[0].source_url is not None


@pytest.mark.asyncio
async def test_con_researcher_zero_evidence_returns_exact_message() -> None:
    gemini = AsyncMock()
    search_service = AsyncMock()
    search_service.search_many.return_value = [
        SearchResponse(query="earth orbits sun debunk", results=[], total_results=0)
    ]

    agent = ConResearcherAgent(gemini_client=gemini, search_service=search_service)
    response = await agent.run("Earth orbits the Sun.", queries=["earth orbits sun debunk"])

    assert response.success is True
    assert response.data is not None
    assert response.data.insufficient_evidence is True
    assert response.data.findings_summary == CON_INSUFFICIENT_MESSAGE
    assert response.data.opposing_arguments == []
    gemini.generate_structured.assert_not_awaited()
