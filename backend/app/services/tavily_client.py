"""Reusable asynchronous Tavily Search API client.

Responsibilities:
    - Execute single and batched web searches against Tavily via ``httpx``.
    - Support configurable ``max_results``, ``search_depth``, ``topic``,
      ``include_answer``, ``include_images``, and ``include_raw_content``.
    - Handle timeouts, rate limits (429), transient failures, and retries cleanly.
    - Keep the Tavily API key out of all logs and error messages.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Sequence
from typing import Any

import httpx

from app.config import (
    Settings,
    check_configuration,
    get_settings,
    validate_api_key_format,
)
from app.core.exceptions import (
    TavilyInvalidResponseException,
    TavilyRateLimitException,
    TavilyServiceException,
    TavilyTimeoutException,
)
from app.core.logging import get_logger
from app.schemas.search import SearchConfig, SearchDepth, SearchTopic
from app.utils.retry import RETRYABLE_HTTP_STATUS_CODES, execute_with_retry

logger = get_logger(__name__)


class _RetryableTavilyError(Exception):
    """Internal wrapper marking transient Tavily errors eligible for retry."""

    def __init__(self, wrapped: TavilyServiceException) -> None:
        super().__init__(wrapped.message)
        self.wrapped = wrapped


class TavilyClient:
    """Async client wrapper for the Tavily Search REST API."""

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        api_key: str | None = None,
        api_url: str | None = None,
        timeout_seconds: float | None = None,
        max_retries: int | None = None,
        base_delay: float | None = None,
        max_delay: float | None = None,
        default_config: SearchConfig | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        resolved_settings = settings or get_settings()
        self._settings = resolved_settings
        self._key_from_settings = api_key is None
        self._api_key = (
            api_key if api_key is not None else resolved_settings.TAVILY_API_KEY
        ).strip()
        self._api_url = (api_url or resolved_settings.TAVILY_API_URL).strip()
        self.timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else resolved_settings.TAVILY_TIMEOUT_SECONDS
        )
        self.max_retries = (
            max_retries
            if max_retries is not None
            else resolved_settings.TAVILY_MAX_RETRIES
        )
        self.base_delay = (
            base_delay
            if base_delay is not None
            else resolved_settings.RETRY_BASE_DELAY_SECONDS
        )
        self.max_delay = (
            max_delay
            if max_delay is not None
            else resolved_settings.RETRY_MAX_DELAY_SECONDS
        )
        self.default_config = default_config or SearchConfig(
            max_results=resolved_settings.TAVILY_DEFAULT_MAX_RESULTS,
            search_depth=SearchDepth(resolved_settings.TAVILY_DEFAULT_SEARCH_DEPTH),
        )
        self._http_client = http_client

    def _require_api_key(self) -> None:
        fmt_err = validate_api_key_format(
            "TAVILY_API_KEY",
            self._api_key,
            enforce_tavily_prefix=self._key_from_settings,
        )
        if fmt_err is None:
            return

        if self._key_from_settings:
            diag = check_configuration(self._settings)
            tavily_issues = [
                e for e in diag.errors if "TAVILY_API_KEY" in e or ".env" in e
            ]
            if not tavily_issues:
                tavily_issues = [fmt_err]
            logger.error(
                "tavily_configuration_error",
                env_found=diag.env_found,
                resolved_env_path=diag.resolved_env_path,
                cwd=diag.cwd,
                issues=tavily_issues,
                invalid_key_names=diag.invalid_key_names,
            )
            safe_details = "; ".join(tavily_issues)
            raise TavilyServiceException(
                f"Configuration Error: {safe_details}.",
                code="TAVILY_NOT_CONFIGURED",
                details={"issues": tavily_issues, "env_found": diag.env_found},
            )

        raise TavilyServiceException(
            "TAVILY_API_KEY is not configured.",
            code="TAVILY_NOT_CONFIGURED",
        )

    def _resolve_config(
        self,
        config: SearchConfig | None,
        *,
        max_results: int | None = None,
        search_depth: SearchDepth | str | None = None,
        topic: SearchTopic | str | None = None,
        include_answer: bool | None = None,
        include_images: bool | None = None,
        include_raw_content: bool | None = None,
    ) -> SearchConfig:
        base = config or self.default_config
        updates: dict[str, Any] = {}
        if max_results is not None:
            updates["max_results"] = max_results
        if search_depth is not None:
            updates["search_depth"] = SearchDepth(search_depth)
        if topic is not None:
            updates["topic"] = SearchTopic(topic)
        if include_answer is not None:
            updates["include_answer"] = include_answer
        if include_images is not None:
            updates["include_images"] = include_images
        if include_raw_content is not None:
            updates["include_raw_content"] = include_raw_content
        return base.model_copy(update=updates) if updates else base

    def _extract_error_message(self, response: httpx.Response) -> str:
        try:
            body = response.json()
            if isinstance(body, dict):
                detail = body.get("detail") or body.get("error") or body.get("message")
                if detail:
                    return str(detail)
        except ValueError:
            pass
        return f"Tavily HTTP error {response.status_code}."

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
    ) -> dict[str, Any]:
        """Execute a single Tavily search and return the validated raw JSON dict."""
        cleaned_query = query.strip()
        if not cleaned_query:
            raise ValueError("Search query must not be empty.")

        self._require_api_key()
        resolved = self._resolve_config(
            config,
            max_results=max_results,
            search_depth=search_depth,
            topic=topic,
            include_answer=include_answer,
            include_images=include_images,
            include_raw_content=include_raw_content,
        )

        payload: dict[str, Any] = {
            "api_key": self._api_key,
            "query": cleaned_query,
            "max_results": resolved.max_results,
            "search_depth": resolved.search_depth.value,
            "topic": resolved.topic.value,
            "include_answer": resolved.include_answer,
            "include_images": resolved.include_images,
            "include_raw_content": resolved.include_raw_content,
        }

        start_time = time.perf_counter()
        logger.info(
            "tavily_request",
            query_length=len(cleaned_query),
            max_results=resolved.max_results,
            search_depth=resolved.search_depth.value,
            topic=resolved.topic.value,
        )

        async def _attempt() -> dict[str, Any]:
            try:
                if self._http_client is not None:
                    response = await self._http_client.post(
                        self._api_url,
                        json=payload,
                        timeout=self.timeout_seconds,
                    )
                else:
                    async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                        response = await client.post(self._api_url, json=payload)
            except (httpx.TimeoutException, TimeoutError) as exc:
                raise _RetryableTavilyError(
                    TavilyTimeoutException(
                        f"Tavily API request timed out after {self.timeout_seconds}s."
                    )
                ) from exc
            except httpx.RequestError as exc:
                raise _RetryableTavilyError(
                    TavilyServiceException(
                        f"Network failure while contacting Tavily API: {type(exc).__name__}.",
                        code="TAVILY_NETWORK_ERROR",
                    )
                ) from exc

            status_code = response.status_code
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            logger.info(
                "tavily_response",
                status_code=status_code,
                duration_ms=duration_ms,
            )

            if status_code == 429:
                msg = self._extract_error_message(response)
                raise _RetryableTavilyError(TavilyRateLimitException(msg))

            if status_code in RETRYABLE_HTTP_STATUS_CODES:
                msg = self._extract_error_message(response)
                raise _RetryableTavilyError(
                    TavilyServiceException(
                        msg,
                        code="TAVILY_UPSTREAM_ERROR",
                        details={"status_code": status_code},
                    )
                )

            if status_code >= 400:
                msg = self._extract_error_message(response)
                raise TavilyServiceException(
                    msg,
                    code="TAVILY_CLIENT_ERROR",
                    details={"status_code": status_code},
                )

            try:
                body = response.json()
            except ValueError as exc:
                raise TavilyInvalidResponseException(
                    "Tavily API returned non-JSON HTTP response body."
                ) from exc

            if not isinstance(body, dict) or not isinstance(body.get("results"), list):
                raise TavilyInvalidResponseException(
                    "Tavily API response is missing a valid 'results' list."
                )

            return body

        try:
            body = await execute_with_retry(
                _attempt,
                max_retries=self.max_retries,
                base_delay=self.base_delay,
                max_delay=self.max_delay,
                retry_exceptions=(_RetryableTavilyError,),
                operation_name="tavily.search",
            )
        except _RetryableTavilyError as exc:
            logger.error(
                "tavily_request_failed",
                code=exc.wrapped.code,
                error=exc.wrapped.message,
            )
            raise exc.wrapped from exc

        return body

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
    ) -> list[dict[str, Any]]:
        """Execute multiple Tavily searches concurrently with bounded concurrency."""
        if not queries:
            return []
        if max_concurrency < 1:
            raise ValueError("max_concurrency must be at least 1.")

        semaphore = asyncio.Semaphore(max_concurrency)

        async def _bounded_search(q: str) -> dict[str, Any]:
            async with semaphore:
                return await self.search(
                    q,
                    config=config,
                    max_results=max_results,
                    search_depth=search_depth,
                    topic=topic,
                    include_answer=include_answer,
                    include_images=include_images,
                    include_raw_content=include_raw_content,
                )

        return list(await asyncio.gather(*(_bounded_search(q) for q in queries)))
