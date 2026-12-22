"""Pydantic schemas for web search configuration and normalized results."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field

from app.utils.time import utc_now_iso


class SearchDepth(str, Enum):
    """Tavily search depth mode."""

    BASIC = "basic"
    ADVANCED = "advanced"


class SearchTopic(str, Enum):
    """Tavily topic focus."""

    GENERAL = "general"
    NEWS = "news"
    FINANCE = "finance"


class SearchConfig(BaseModel):
    """Configurable parameters forwarded to Tavily Search."""

    max_results: int = Field(default=5, ge=1, le=20)
    search_depth: SearchDepth = Field(default=SearchDepth.BASIC)
    topic: SearchTopic = Field(default=SearchTopic.GENERAL)
    include_answer: bool = Field(default=False)
    include_images: bool = Field(default=False)
    include_raw_content: bool = Field(default=False)


class SearchResult(BaseModel):
    """Normalized representation of a single search result item."""

    title: str = Field(..., description="Title of the retrieved page.")
    url: str = Field(..., description="Original source URL reported by search.")
    content: str = Field(..., description="Extracted snippet or summary text.")
    score: float | None = Field(default=None, description="Search relevance score.")
    published_date: str | None = Field(
        default=None,
        description="Publication date if provided by the search API, else None.",
    )
    raw_content: str | None = Field(
        default=None,
        description="Full raw content when requested via include_raw_content.",
    )
    query: str = Field(..., description="Search query that produced this result.")


class SearchResponse(BaseModel):
    """Normalized response returned by SearchService."""

    query: str = Field(..., description="Executed search query.")
    results: list[SearchResult] = Field(default_factory=list)
    answer: str | None = Field(default=None, description="Optional Tavily answer summary.")
    images: list[str] = Field(default_factory=list, description="Optional image URLs.")
    response_time_ms: float | None = Field(default=None, ge=0)
    retrieved_at: str = Field(default_factory=utc_now_iso)
    total_results: int = Field(default=0, ge=0)
