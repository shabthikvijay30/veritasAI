"""Common API error response schemas."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ErrorDetail(BaseModel):
    """Structured detail payload for API errors."""

    code: str = Field(..., description="Machine-readable error identifier.")
    message: str = Field(..., description="Human-readable summary of the error.")
    details: Any = Field(default=None, description="Optional structured context.")
    path: str = Field(..., description="Request path where the error occurred.")
    timestamp: str = Field(..., description="UTC ISO-8601 timestamp.")


class ErrorResponse(BaseModel):
    """Top-level consistent JSON envelope returned for all API errors."""

    error: ErrorDetail
