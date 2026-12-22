"""Pydantic schemas for Google Gemini / LLM responses."""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class LLMUsage(BaseModel):
    """Token accounting metadata reported by an LLM provider."""

    prompt_tokens: int | None = Field(default=None, ge=0)
    completion_tokens: int | None = Field(default=None, ge=0)
    total_tokens: int | None = Field(default=None, ge=0)


class LLMResponse(BaseModel, Generic[T]):
    """Standardized response envelope returned by GeminiClient methods."""

    text: str = Field(..., description="Raw text output returned by the model.")
    model: str = Field(..., description="Model identifier used for generation.")
    data: T | None = Field(
        default=None,
        description="Parsed JSON payload or validated Pydantic model instance.",
    )
    usage: LLMUsage | None = Field(default=None, description="Token usage metadata.")
    finish_reason: str | None = Field(default=None, description="Provider finish reason.")
    duration_ms: float | None = Field(default=None, ge=0, description="Request duration in ms.")
