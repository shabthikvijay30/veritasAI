"""Pydantic request and response schemas for REST API endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from app.schemas.category import ClaimCategory
from app.schemas.investigation import InvestigationSummaryDTO


class CreateInvestigationRequest(BaseModel):
    """Request payload for ``POST /api/investigations``."""

    claim: str = Field(
        ...,
        min_length=10,
        max_length=600,
        description="Viral claim or statement to investigate (10-600 characters).",
        examples=["Regular aerobic exercise reduces resting blood pressure in adults."],
    )

    @field_validator("claim", mode="before")
    @classmethod
    def strip_claim(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value


class CreateInvestigationResponse(BaseModel):
    """Immediate async response returned by ``POST /api/investigations``."""

    investigation_id: str
    status: str
    claim: str
    started_at: str
    category: str | None = None
    category_confidence: float | None = None
    category_reason: str | None = None
    classification: ClaimCategory | None = None


class InvestigationHistoryResponse(BaseModel):
    """Paginated response returned by ``GET /api/investigations``."""

    items: list[InvestigationSummaryDTO] = Field(default_factory=list)
    total: int = Field(..., ge=0)
    limit: int = Field(..., ge=1)
    offset: int = Field(..., ge=0)


class DeleteInvestigationResponse(BaseModel):
    """Confirmation payload returned by ``DELETE /api/investigations/{id}``."""

    investigation_id: str
    deleted: bool
