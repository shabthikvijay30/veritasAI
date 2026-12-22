"""Pydantic schemas for automatic claim categorization."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class ClaimCategoryName(str, Enum):
    """Canonical supported claim categories in VeritasAI."""

    MEDICAL_HEALTH = "Medical & Health"
    FOOD_NUTRITION = "Food & Nutrition"
    SCIENCE = "Science"
    SPACE_ASTRONOMY = "Space & Astronomy"
    TECHNOLOGY_AI = "Technology & AI"
    CYBERSECURITY_PRIVACY = "Cybersecurity & Privacy"
    POLITICS = "Politics"
    GEOPOLITICS_DEFENSE = "Geopolitics & Defense"
    ECONOMICS_FINANCE = "Economics & Finance"
    BUSINESS = "Business"
    CONSUMER_PRODUCT = "Consumer & Product Claims"
    ENVIRONMENT_CLIMATE = "Environment & Climate"
    ENERGY_TRANSPORTATION = "Energy & Transportation"
    EDUCATION = "Education"
    CRIME_LAW = "Crime & Law"
    SPORTS = "Sports"
    ENTERTAINMENT = "Entertainment"
    HISTORY = "History"
    SOCIAL_MEDIA_RUMOR = "Social Media / Viral Rumor"
    GENERAL = "General"
    UNKNOWN = "Unknown"


class ClaimCategory(BaseModel):
    """Structured classification output for a submitted claim."""

    category: ClaimCategoryName = Field(
        default=ClaimCategoryName.GENERAL,
        description="Canonical domain category of the claim.",
    )
    confidence: float = Field(
        default=0.7,
        ge=0.0,
        le=1.0,
        description="Normalized classification confidence (0.0 - 1.0).",
    )
    reason: str = Field(
        ...,
        description="Concise explanation of why the claim belongs to this category.",
    )
