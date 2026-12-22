"""Reusable asynchronous Google Gemini API client.

Responsibilities:
    - Execute async ``generateContent`` calls via ``httpx`` using environment configuration.
    - Support plain text, JSON, and Pydantic-validated structured outputs.
    - Enforce timeouts, exponential-backoff retries, structured logging, and strict error mapping.
    - Keep API keys strictly inside the ``x-goog-api-key`` header and never expose them in logs.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.config import (
    Settings,
    check_configuration,
    get_settings,
    validate_api_key_format,
)
from app.core.exceptions import (
    GeminiInvalidResponseException,
    GeminiQuotaException,
    GeminiServiceException,
    GeminiTimeoutException,
)
from app.core.logging import get_logger
from app.schemas.ai import LLMResponse, LLMUsage
from app.utils.retry import RETRYABLE_HTTP_STATUS_CODES, execute_with_retry

logger = get_logger(__name__)

TModel = TypeVar("TModel", bound=BaseModel)

_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*\n?(.*?)\n?\s*```$", re.DOTALL | re.IGNORECASE)
_GEMINI_TYPE_MAP: dict[str, str] = {
    "object": "OBJECT",
    "array": "ARRAY",
    "string": "STRING",
    "integer": "INTEGER",
    "number": "NUMBER",
    "boolean": "BOOLEAN",
}


class _RetryableGeminiError(Exception):
    """Internal wrapper marking transient Gemini errors eligible for retry."""

    def __init__(self, wrapped: GeminiServiceException) -> None:
        super().__init__(wrapped.message)
        self.wrapped = wrapped


def _strip_code_fences(text: str) -> str:
    """Remove optional Markdown JSON code fences around a model response."""
    stripped = text.strip()
    match = _CODE_FENCE_RE.match(stripped)
    return match.group(1).strip() if match else stripped


def _to_gemini_schema(schema: dict[str, Any], defs: dict[str, Any] | None = None) -> dict[str, Any]:
    """Convert a Pydantic v2 JSON Schema into a Gemini-compatible responseSchema dict."""
    root_defs = defs if defs is not None else schema.get("$defs", {})

    if "$ref" in schema:
        ref_name = schema["$ref"].rsplit("/", 1)[-1]
        resolved = root_defs.get(ref_name, {})
        return _to_gemini_schema(resolved, root_defs)

    if "anyOf" in schema:
        options = [opt for opt in schema["anyOf"] if isinstance(opt, dict)]
        non_null = [opt for opt in options if opt.get("type") != "null"]
        has_null = len(non_null) < len(options)
        if len(non_null) == 1:
            converted = _to_gemini_schema(non_null[0], root_defs)
            if has_null:
                converted["nullable"] = True
            if "description" in schema and "description" not in converted:
                converted["description"] = schema["description"]
            return converted

    result: dict[str, Any] = {}
    schema_type = schema.get("type")
    if isinstance(schema_type, str) and schema_type in _GEMINI_TYPE_MAP:
        result["type"] = _GEMINI_TYPE_MAP[schema_type]

    if "description" in schema:
        result["description"] = schema["description"]
    if "enum" in schema:
        result["enum"] = schema["enum"]
    if "nullable" in schema:
        result["nullable"] = bool(schema["nullable"])
    if "minimum" in schema:
        result["minimum"] = schema["minimum"]
    if "maximum" in schema:
        result["maximum"] = schema["maximum"]

    if "properties" in schema and isinstance(schema["properties"], dict):
        result["properties"] = {
            prop_name: _to_gemini_schema(prop_schema, root_defs)
            for prop_name, prop_schema in schema["properties"].items()
            if isinstance(prop_schema, dict)
        }
        if "required" in schema and isinstance(schema["required"], list):
            result["required"] = list(schema["required"])

    if "items" in schema and isinstance(schema["items"], dict):
        result["items"] = _to_gemini_schema(schema["items"], root_defs)

    return result


class GeminiClient:
    """Async client wrapper for Google Gemini text, JSON, and structured generation."""

    def __init__(
        self,
        *,
        settings: Settings | None = None,
        api_key: str | None = None,
        model: str | None = None,
        base_url: str | None = None,
        timeout_seconds: float | None = None,
        max_retries: int | None = None,
        base_delay: float | None = None,
        max_delay: float | None = None,
        http_client: httpx.AsyncClient | None = None,
    ) -> None:
        resolved_settings = settings or get_settings()
        self._settings = resolved_settings
        self._key_from_settings = api_key is None
        self._api_key = (
            api_key if api_key is not None else resolved_settings.GEMINI_API_KEY
        ).strip()
        self.model = (model or resolved_settings.GEMINI_MODEL).strip()
        self._base_url = (base_url or resolved_settings.GEMINI_API_BASE_URL).rstrip("/")
        self.timeout_seconds = (
            timeout_seconds
            if timeout_seconds is not None
            else resolved_settings.GEMINI_TIMEOUT_SECONDS
        )
        self.max_retries = (
            max_retries
            if max_retries is not None
            else resolved_settings.GEMINI_MAX_RETRIES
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
        self._http_client = http_client

    def _require_api_key(self) -> None:
        fmt_err = validate_api_key_format("GEMINI_API_KEY", self._api_key)
        if fmt_err is None:
            return

        if self._key_from_settings:
            diag = check_configuration(self._settings)
            gemini_issues = [
                e for e in diag.errors if "GEMINI_API_KEY" in e or ".env" in e
            ]
            if not gemini_issues:
                gemini_issues = [fmt_err]
            logger.error(
                "gemini_configuration_error",
                env_found=diag.env_found,
                resolved_env_path=diag.resolved_env_path,
                cwd=diag.cwd,
                issues=gemini_issues,
                invalid_key_names=diag.invalid_key_names,
            )
            safe_details = "; ".join(gemini_issues)
            raise GeminiServiceException(
                f"Configuration Error: {safe_details}.",
                code="GEMINI_NOT_CONFIGURED",
                details={"issues": gemini_issues, "env_found": diag.env_found},
            )

        raise GeminiServiceException(
            "GEMINI_API_KEY is not configured.",
            code="GEMINI_NOT_CONFIGURED",
        )

    def _build_endpoint(self, model_name: str) -> str:
        return f"{self._base_url}/models/{model_name}:generateContent"

    def _build_payload(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
        response_mime_type: str | None = None,
        response_schema: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        }
        if system_instruction:
            payload["systemInstruction"] = {"parts": [{"text": system_instruction}]}

        generation_config: dict[str, Any] = {}
        if temperature is not None:
            generation_config["temperature"] = temperature
        if max_output_tokens is not None:
            generation_config["maxOutputTokens"] = max_output_tokens
        if response_mime_type:
            generation_config["responseMimeType"] = response_mime_type
        if response_schema:
            generation_config["responseSchema"] = response_schema
        if generation_config:
            payload["generationConfig"] = generation_config

        return payload

    def _extract_error_message(self, response: httpx.Response) -> str:
        try:
            body = response.json()
            if isinstance(body, dict):
                error_obj = body.get("error")
                if isinstance(error_obj, dict) and error_obj.get("message"):
                    return str(error_obj["message"])
        except ValueError:
            pass
        return f"Gemini HTTP error {response.status_code}."

    def _extract_text_and_meta(
        self,
        body: Any,
    ) -> tuple[str, LLMUsage | None, str | None]:
        if not isinstance(body, dict):
            raise GeminiInvalidResponseException("Gemini response body is not a JSON object.")

        candidates = body.get("candidates")
        if not isinstance(candidates, list) or not candidates:
            raise GeminiInvalidResponseException("Gemini response did not contain any candidates.")

        first = candidates[0]
        if not isinstance(first, dict):
            raise GeminiInvalidResponseException("Gemini candidate entry is invalid.")

        finish_reason = first.get("finishReason")
        content = first.get("content")
        parts = content.get("parts") if isinstance(content, dict) else None
        if not isinstance(parts, list) or not parts:
            raise GeminiInvalidResponseException(
                "Gemini candidate did not contain text parts.",
                details={"finish_reason": finish_reason},
            )

        texts = [str(part["text"]) for part in parts if isinstance(part, dict) and "text" in part]
        combined_text = "".join(texts).strip()
        if not combined_text:
            raise GeminiInvalidResponseException(
                "Gemini candidate returned empty text.",
                details={"finish_reason": finish_reason},
            )

        usage: LLMUsage | None = None
        usage_raw = body.get("usageMetadata")
        if isinstance(usage_raw, dict):
            usage = LLMUsage(
                prompt_tokens=usage_raw.get("promptTokenCount"),
                completion_tokens=usage_raw.get("candidatesTokenCount"),
                total_tokens=usage_raw.get("totalTokenCount"),
            )

        return combined_text, usage, str(finish_reason) if finish_reason is not None else None

    async def _post_request(
        self,
        *,
        endpoint: str,
        payload: dict[str, Any],
        model_name: str,
        mode: str,
    ) -> tuple[dict[str, Any], float]:
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self._api_key,
        }
        start_time = time.perf_counter()

        logger.info("gemini_request", model=model_name, mode=mode)

        async def _attempt() -> dict[str, Any]:
            try:
                if self._http_client is not None:
                    response = await self._http_client.post(
                        endpoint,
                        json=payload,
                        headers=headers,
                        timeout=self.timeout_seconds,
                    )
                else:
                    async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
                        response = await client.post(endpoint, json=payload, headers=headers)
            except (httpx.TimeoutException, TimeoutError) as exc:
                raise _RetryableGeminiError(
                    GeminiTimeoutException(
                        f"Gemini API request timed out after {self.timeout_seconds}s."
                    )
                ) from exc
            except httpx.RequestError as exc:
                raise _RetryableGeminiError(
                    GeminiServiceException(
                        f"Network failure while contacting Gemini API: {type(exc).__name__}.",
                        code="GEMINI_NETWORK_ERROR",
                    )
                ) from exc

            status_code = response.status_code
            duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
            logger.info(
                "gemini_response",
                model=model_name,
                mode=mode,
                status_code=status_code,
                duration_ms=duration_ms,
            )

            if status_code == 429:
                msg = self._extract_error_message(response)
                raise _RetryableGeminiError(GeminiQuotaException(msg))

            if status_code in RETRYABLE_HTTP_STATUS_CODES:
                msg = self._extract_error_message(response)
                raise _RetryableGeminiError(
                    GeminiServiceException(
                        msg,
                        code="GEMINI_UPSTREAM_ERROR",
                        details={"status_code": status_code},
                    )
                )

            if status_code >= 400:
                msg = self._extract_error_message(response)
                raise GeminiServiceException(
                    msg,
                    code="GEMINI_CLIENT_ERROR",
                    details={"status_code": status_code},
                )

            try:
                return response.json()
            except ValueError as exc:
                raise GeminiInvalidResponseException(
                    "Gemini API returned non-JSON HTTP response body."
                ) from exc

        try:
            body = await execute_with_retry(
                _attempt,
                max_retries=self.max_retries,
                base_delay=self.base_delay,
                max_delay=self.max_delay,
                retry_exceptions=(_RetryableGeminiError,),
                operation_name=f"gemini.{mode}",
            )
        except _RetryableGeminiError as exc:
            logger.error(
                "gemini_request_failed",
                model=model_name,
                mode=mode,
                code=exc.wrapped.code,
                error=exc.wrapped.message,
            )
            raise exc.wrapped from exc

        duration_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return body, duration_ms

    async def generate_text(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
        model: str | None = None,
    ) -> LLMResponse[None]:
        """Generate a plain text response from Google Gemini."""
        self._require_api_key()
        model_name = (model or self.model).strip()
        payload = self._build_payload(
            prompt,
            system_instruction=system_instruction,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        body, duration_ms = await self._post_request(
            endpoint=self._build_endpoint(model_name),
            payload=payload,
            model_name=model_name,
            mode="text",
        )
        text, usage, finish_reason = self._extract_text_and_meta(body)
        return LLMResponse[None](
            text=text,
            model=model_name,
            data=None,
            usage=usage,
            finish_reason=finish_reason,
            duration_ms=duration_ms,
        )

    async def generate_json(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
        model: str | None = None,
    ) -> LLMResponse[Any]:
        """Generate and parse a JSON response from Google Gemini."""
        self._require_api_key()
        model_name = (model or self.model).strip()
        payload = self._build_payload(
            prompt,
            system_instruction=system_instruction,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            response_mime_type="application/json",
        )
        body, duration_ms = await self._post_request(
            endpoint=self._build_endpoint(model_name),
            payload=payload,
            model_name=model_name,
            mode="json",
        )
        text, usage, finish_reason = self._extract_text_and_meta(body)
        cleaned = _strip_code_fences(text)
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            logger.warning("gemini_invalid_json", model=model_name, error=str(exc))
            raise GeminiInvalidResponseException(
                "Gemini response could not be parsed as valid JSON.",
                details={"error": str(exc)},
            ) from exc

        return LLMResponse[Any](
            text=text,
            model=model_name,
            data=parsed,
            usage=usage,
            finish_reason=finish_reason,
            duration_ms=duration_ms,
        )

    async def generate_structured(
        self,
        prompt: str,
        response_model: type[TModel],
        *,
        system_instruction: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
        model: str | None = None,
    ) -> LLMResponse[TModel]:
        """Generate a schema-constrained response validated against a Pydantic model."""
        self._require_api_key()
        model_name = (model or self.model).strip()
        gemini_schema = _to_gemini_schema(response_model.model_json_schema())
        payload = self._build_payload(
            prompt,
            system_instruction=system_instruction,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            response_mime_type="application/json",
            response_schema=gemini_schema,
        )
        body, duration_ms = await self._post_request(
            endpoint=self._build_endpoint(model_name),
            payload=payload,
            model_name=model_name,
            mode="structured",
        )
        text, usage, finish_reason = self._extract_text_and_meta(body)
        cleaned = _strip_code_fences(text)

        try:
            parsed_raw = json.loads(cleaned)
        except json.JSONDecodeError as exc:
            logger.warning("gemini_structured_invalid_json", model=model_name, error=str(exc))
            raise GeminiInvalidResponseException(
                "Gemini structured response was not valid JSON.",
                details={"error": str(exc)},
            ) from exc

        try:
            validated = response_model.model_validate(parsed_raw)
        except ValidationError as exc:
            logger.warning(
                "gemini_structured_schema_mismatch",
                model=model_name,
                schema=response_model.__name__,
                error_count=len(exc.errors()),
            )
            raise GeminiInvalidResponseException(
                f"Gemini response did not match schema {response_model.__name__}.",
                details={"errors": exc.errors()},
            ) from exc

        return LLMResponse[TModel](
            text=text,
            model=model_name,
            data=validated,
            usage=usage,
            finish_reason=finish_reason,
            duration_ms=duration_ms,
        )
