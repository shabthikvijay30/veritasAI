"""Higher-level web search service normalizing Tavily responses into typed models.

Responsibilities:
    - Accept search queries and optional SearchConfig overrides.
    - Delegate HTTP execution to ``TavilyClient``.
    - Normalize raw Tavily payloads into ``SearchResponse`` and ``SearchResult`` objects.
    - Preserve publication dates strictly as reported (never invent missing dates).
    - Perform zero AI reasoning.
"""

from __future__ import annotations

import time
from collections import OrderedDict
from collections.abc import Sequence
from typing import Any

from app.config import Settings, get_settings
from app.core.exceptions import TavilyInvalidResponseException
from app.core.logging import get_logger
from app.schemas.search import (
    SearchConfig,
    SearchDepth,
    SearchResponse,
    SearchResult,
    SearchTopic,
)
from app.services.tavily_client import TavilyClient
from app.utils.time import utc_now_iso

logger = get_logger(__name__)


def _clean_optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None


class SearchService:
    """Service that orchestrates Tavily requests and returns normalized SearchResponses."""

    def __init__(
        self,
        tavily_client: TavilyClient | None = None,
        *,
        settings: Settings | None = None,
        cache_ttl_seconds: float = 300.0,
        cache_max_entries: int = 128,
    ) -> None:
        resolved_settings = settings or get_settings()
        self._settings = resolved_settings
        self._client = tavily_client or TavilyClient(settings=resolved_settings)
        self._cache_ttl = max(0.0, cache_ttl_seconds)
        self._cache_max = max(0, cache_max_entries)
        self._cache: OrderedDict[tuple[Any, ...], tuple[float, SearchResponse]] = OrderedDict()

    def _cache_key(self, query: str, config: SearchConfig | None) -> tuple[Any, ...]:
        cfg = config or self._client.default_config
        return (
            query.lower(),
            cfg.max_results,
            cfg.search_depth.value,
            cfg.topic.value,
            cfg.include_answer,
            cfg.include_images,
            cfg.include_raw_content,
        )

    def _get_cached(self, key: tuple[Any, ...]) -> SearchResponse | None:
        if self._cache_ttl <= 0 or self._cache_max <= 0:
            return None
        entry = self._cache.get(key)
        if entry is None:
            return None
        expires_at, response = entry
        if time.monotonic() > expires_at:
            self._cache.pop(key, None)
            return None
        self._cache.move_to_end(key)
        return response

    def _set_cached(self, key: tuple[Any, ...], response: SearchResponse) -> None:
        if self._cache_ttl <= 0 or self._cache_max <= 0:
            return
        self._cache[key] = (time.monotonic() + self._cache_ttl, response)
        self._cache.move_to_end(key)
        while len(self._cache) > self._cache_max:
            self._cache.popitem(last=False)

    def _normalize_response(self, query: str, raw: dict[str, Any]) -> SearchResponse:
        raw_results = raw.get("results")
        if not isinstance(raw_results, list):
            raise TavilyInvalidResponseException(
                "Tavily response is missing a valid 'results' list."
            )

        normalized_results: list[SearchResult] = []
        for entry in raw_results:
            if not isinstance(entry, dict):
                logger.warning("tavily_skip_invalid_result_entry", entry_type=type(entry).__name__)
                continue

            url = _clean_optional_str(entry.get("url"))
            if not url:
                continue

            title = _clean_optional_str(entry.get("title")) or url
            content = _clean_optional_str(entry.get("content")) or ""
            score_raw = entry.get("score")
            score: float | None = None
            if isinstance(score_raw, (int, float)):
                score = float(score_raw)

            normalized_results.append(
                SearchResult(
                    title=title,
                    url=url,
                    content=content,
                    score=score,
                    published_date=_clean_optional_str(entry.get("published_date")),
                    raw_content=_clean_optional_str(entry.get("raw_content")),
                    query=query,
                )
            )

        response_time_raw = raw.get("response_time")
        response_time_ms: float | None = None
        if isinstance(response_time_raw, (int, float)):
            # Tavily reports response_time in seconds.
            response_time_ms = round(float(response_time_raw) * 1000, 2)

        images_raw = raw.get("images")
        images = [str(img) for img in images_raw if img] if isinstance(images_raw, list) else []

        return SearchResponse(
            query=query,
            results=normalized_results,
            answer=_clean_optional_str(raw.get("answer")),
            images=images,
            response_time_ms=response_time_ms,
            retrieved_at=utc_now_iso(),
            total_results=len(normalized_results),
        )

    async def search(
        self,
        query: str,
        *,
        config: SearchConfig | None = None,
        max_results: int | None = None,
        search_depth: SearchDepth | str | None = None,
        topic: SearchTopic | str | None = None,
        include_answer: bool | None = None,
        include_images: bool | None = None,
        include_raw_content: bool | None = None,
        use_cache: bool = True,
    ) -> SearchResponse:
        """Run a single normalized web search query."""
        cleaned_query = query.strip()
        resolved_cfg = self._client._resolve_config(
            config,
            max_results=max_results,
            search_depth=search_depth,
            topic=topic,
            include_answer=include_answer,
            include_images=include_images,
            include_raw_content=include_raw_content,
        )
        key = self._cache_key(cleaned_query, resolved_cfg)
        if use_cache:
            cached = self._get_cached(key)
            if cached is not None:
                logger.debug("search_cache_hit", query_length=len(cleaned_query))
                return cached

        raw = await self._client.search(
            cleaned_query,
            config=resolved_cfg,
        )
        normalized = self._normalize_response(cleaned_query, raw)
        if use_cache:
            self._set_cached(key, normalized)
        return normalized

    async def search_many(
        self,
        queries: Sequence[str],
        *,
        config: SearchConfig | None = None,
        max_concurrency: int = 3,
        max_results: int | None = None,
        search_depth: SearchDepth | str | None = None,
        topic: SearchTopic | str | None = None,
        include_answer: bool | None = None,
        include_images: bool | None = None,
        include_raw_content: bool | None = None,
        use_cache: bool = True,
    ) -> list[SearchResponse]:
        """Run multiple normalized web search queries concurrently with cache reuse."""
        cleaned_queries = [q.strip() for q in queries if q and q.strip()]
        if not cleaned_queries:
            return []

        resolved_cfg = self._client._resolve_config(
            config,
            max_results=max_results,
            search_depth=search_depth,
            topic=topic,
            include_answer=include_answer,
            include_images=include_images,
            include_raw_content=include_raw_content,
        )

        results_by_query: dict[str, SearchResponse] = {}
        uncached_queries: list[str] = []

        for q in cleaned_queries:
            if use_cache:
                cached = self._get_cached(self._cache_key(q, resolved_cfg))
                if cached is not None:
                    results_by_query[q] = cached
                    continue
            if q not in results_by_query and q not in uncached_queries:
                uncached_queries.append(q)

        if uncached_queries:
            raw_responses = await self._client.search_many(
                uncached_queries,
                config=resolved_cfg,
                max_concurrency=max_concurrency,
            )
            for query, raw in zip(uncached_queries, raw_responses, strict=True):
                normalized = self._normalize_response(query, raw)
                results_by_query[query] = normalized
                if use_cache:
                    self._set_cached(self._cache_key(query, resolved_cfg), normalized)

        return [results_by_query[q] for q in cleaned_queries]
