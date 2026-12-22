"""Unit tests for TavilyClient and SearchService using mocked HTTP transports."""

from __future__ import annotations

import json

import httpx
import pytest

from app.core.exceptions import (
    TavilyInvalidResponseException,
    TavilyRateLimitException,
    TavilyServiceException,
    TavilyTimeoutException,
)
from app.schemas.search import SearchConfig, SearchDepth, SearchTopic
from app.services.search_service import SearchService
from app.services.tavily_client import TavilyClient


def _sample_tavily_payload(query: str) -> dict:
    return {
        "query": query,
        "answer": None,
        "response_time": 0.42,
        "images": [],
        "results": [
            {
                "title": "WHO Fact Sheet",
                "url": "https://www.who.int/news-room/fact-sheets/detail/test",
                "content": "Official health guidance excerpt.",
                "score": 0.91,
                "published_date": "2026-03-15",
            },
            {
                "title": "Undated Reference",
                "url": "https://example.org/reference",
                "content": "Additional context without date.",
                "score": 0.65,
            },
        ],
    }


@pytest.mark.asyncio
async def test_tavily_search_and_search_service_normalize_response() -> None:
    sent_body: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        sent_body.update(json.loads(request.content.decode()))
        return httpx.Response(200, json=_sample_tavily_payload(sent_body["query"]))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        tavily = TavilyClient(
            api_key="tavily-test-key",
            max_retries=0,
            http_client=http_client,
        )
        service = SearchService(tavily_client=tavily)
        config = SearchConfig(
            max_results=4,
            search_depth=SearchDepth.ADVANCED,
            topic=SearchTopic.NEWS,
            include_answer=True,
            include_images=False,
            include_raw_content=False,
        )
        response = await service.search("WHO vaccine update", config=config)

    assert sent_body["max_results"] == 4
    assert sent_body["search_depth"] == "advanced"
    assert sent_body["topic"] == "news"
    assert sent_body["include_answer"] is True
    assert response.total_results == 2
    assert response.response_time_ms == 420.0
    assert response.results[0].published_date == "2026-03-15"
    assert response.results[1].published_date is None


@pytest.mark.asyncio
async def test_tavily_search_many_runs_all_queries() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode())
        return httpx.Response(200, json=_sample_tavily_payload(body["query"]))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        tavily = TavilyClient(api_key="tavily-test-key", max_retries=0, http_client=http_client)
        service = SearchService(tavily_client=tavily)
        responses = await service.search_many(["query one", "query two"], max_concurrency=2)

    assert len(responses) == 2
    assert [r.query for r in responses] == ["query one", "query two"]


@pytest.mark.asyncio
async def test_tavily_rate_limit_retries_and_raises() -> None:
    attempts = 0

    async def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(429, json={"detail": "Rate limit exceeded"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        tavily = TavilyClient(
            api_key="tavily-test-key",
            max_retries=2,
            base_delay=0.01,
            max_delay=0.02,
            http_client=http_client,
        )
        with pytest.raises(TavilyRateLimitException):
            await tavily.search("test query")

    assert attempts == 3


@pytest.mark.asyncio
async def test_tavily_timeout_and_invalid_payload() -> None:
    async def timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout")

    async with httpx.AsyncClient(transport=httpx.MockTransport(timeout_handler)) as http_client:
        tavily = TavilyClient(
            api_key="tavily-test-key",
            max_retries=1,
            base_delay=0.01,
            http_client=http_client,
        )
        with pytest.raises(TavilyTimeoutException):
            await tavily.search("slow query")

    async def invalid_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"unexpected": True})

    async with httpx.AsyncClient(transport=httpx.MockTransport(invalid_handler)) as http_client:
        tavily = TavilyClient(api_key="tavily-test-key", max_retries=0, http_client=http_client)
        with pytest.raises(TavilyInvalidResponseException):
            await tavily.search("bad response")


@pytest.mark.asyncio
async def test_tavily_missing_api_key_raises_cleanly() -> None:
    tavily = TavilyClient(api_key="", max_retries=0)
    with pytest.raises(TavilyServiceException) as exc_info:
        await tavily.search("hello")
    assert exc_info.value.code == "TAVILY_NOT_CONFIGURED"


@pytest.mark.asyncio
async def test_search_service_reuses_ttl_cache_for_repeated_queries() -> None:
    calls = 0

    async def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        body = json.loads(request.content.decode())
        return httpx.Response(200, json=_sample_tavily_payload(body["query"]))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        tavily = TavilyClient(api_key="tavily-test-key", max_retries=0, http_client=http_client)
        service = SearchService(tavily_client=tavily, cache_ttl_seconds=60.0)

        first = await service.search("WHO vaccine update")
        second = await service.search("who vaccine update")

    assert calls == 1
    assert first.total_results == second.total_results == 2
