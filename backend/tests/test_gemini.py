"""Unit tests for GeminiClient using mocked HTTP transports (no live API calls)."""

from __future__ import annotations

import json

import httpx
import pytest
from pydantic import BaseModel

from app.core.exceptions import (
    GeminiInvalidResponseException,
    GeminiQuotaException,
    GeminiServiceException,
    GeminiTimeoutException,
)
from app.services.gemini_client import GeminiClient


class SampleClaimAnalysis(BaseModel):
    summary: str
    score: int
    tags: list[str]
    optional_note: str | None = None


def _make_gemini_body(text: str, finish_reason: str = "STOP") -> dict:
    return {
        "candidates": [
            {
                "content": {"parts": [{"text": text}]},
                "finishReason": finish_reason,
            }
        ],
        "usageMetadata": {
            "promptTokenCount": 12,
            "candidatesTokenCount": 8,
            "totalTokenCount": 20,
        },
    }


@pytest.mark.asyncio
async def test_generate_text_success_and_header_auth() -> None:
    captured_request: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured_request["url"] = str(request.url)
        captured_request["header_key"] = request.headers.get("x-goog-api-key")
        return httpx.Response(200, json=_make_gemini_body("Hello VeritasAI"))

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as http_client:
        client = GeminiClient(
            api_key="test-secret-key",
            model="gemini-2.5-flash",
            max_retries=1,
            base_delay=0.01,
            http_client=http_client,
        )
        res = await client.generate_text("Say hello")

    assert res.text == "Hello VeritasAI"
    assert res.model == "gemini-2.5-flash"
    assert res.usage is not None and res.usage.total_tokens == 20
    assert res.finish_reason == "STOP"
    assert captured_request["header_key"] == "test-secret-key"
    assert "test-secret-key" not in captured_request["url"]


@pytest.mark.asyncio
async def test_generate_json_parses_fenced_json() -> None:
    payload = '```json\n{"status": "ok", "count": 3}\n```'

    async def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_make_gemini_body(payload))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        client = GeminiClient(api_key="test-key", max_retries=0, http_client=http_client)
        res = await client.generate_json("Return json")

    assert res.data == {"status": "ok", "count": 3}


@pytest.mark.asyncio
async def test_generate_structured_validates_pydantic_model() -> None:
    raw_json = json.dumps({"summary": "Clear", "score": 88, "tags": ["verified"]})
    sent_payload: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        sent_payload.update(json.loads(request.content.decode()))
        return httpx.Response(200, json=_make_gemini_body(raw_json))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http_client:
        client = GeminiClient(api_key="test-key", max_retries=0, http_client=http_client)
        res = await client.generate_structured("Analyze", SampleClaimAnalysis)

    assert isinstance(res.data, SampleClaimAnalysis)
    assert res.data.score == 88
    assert res.data.optional_note is None
    assert sent_payload["generationConfig"]["responseMimeType"] == "application/json"
    schema = sent_payload["generationConfig"]["responseSchema"]
    assert schema["type"] == "OBJECT"
    assert schema["properties"]["optional_note"]["nullable"] is True


@pytest.mark.asyncio
async def test_generate_structured_raises_on_invalid_json_or_schema() -> None:
    async def bad_json_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_make_gemini_body("not json {"))

    async with httpx.AsyncClient(transport=httpx.MockTransport(bad_json_handler)) as http_client:
        client = GeminiClient(api_key="test-key", max_retries=0, http_client=http_client)
        with pytest.raises(GeminiInvalidResponseException):
            await client.generate_json("Return json")

    async def bad_schema_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_make_gemini_body('{"summary": "only summary"}'))

    async with httpx.AsyncClient(transport=httpx.MockTransport(bad_schema_handler)) as http_client:
        client = GeminiClient(api_key="test-key", max_retries=0, http_client=http_client)
        with pytest.raises(GeminiInvalidResponseException):
            await client.generate_structured("Analyze", SampleClaimAnalysis)


@pytest.mark.asyncio
async def test_retries_and_quota_error_mapping() -> None:
    attempts = 0

    async def rate_limited_handler(_request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(429, json={"error": {"message": "Quota exceeded"}})

    async with httpx.AsyncClient(transport=httpx.MockTransport(rate_limited_handler)) as http_client:
        client = GeminiClient(
            api_key="test-key",
            max_retries=2,
            base_delay=0.01,
            max_delay=0.02,
            http_client=http_client,
        )
        with pytest.raises(GeminiQuotaException):
            await client.generate_text("Hi")

    assert attempts == 3


@pytest.mark.asyncio
async def test_timeout_error_mapping() -> None:
    async def timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Timed out")

    async with httpx.AsyncClient(transport=httpx.MockTransport(timeout_handler)) as http_client:
        client = GeminiClient(
            api_key="test-key",
            max_retries=1,
            base_delay=0.01,
            http_client=http_client,
        )
        with pytest.raises(GeminiTimeoutException):
            await client.generate_text("Slow call")


@pytest.mark.asyncio
async def test_missing_api_key_raises_cleanly() -> None:
    client = GeminiClient(api_key="", max_retries=0)
    with pytest.raises(GeminiServiceException) as exc_info:
        await client.generate_text("Hello")
    assert exc_info.value.code == "GEMINI_NOT_CONFIGURED"
