"""Deterministic source credibility scoring service (zero AI).

Responsibilities:
    - Compute a reproducible 0-100 credibility score from objective metadata:
      source category, publication date recency, HTTPS usage, domain reputation,
      and duplicate count.
    - Map the numeric score to a ``CredibilityLevel`` bucket.
    - Provide an auditable breakdown dictionary and human-readable explanation.
"""

from __future__ import annotations

from datetime import datetime, timezone

from app.schemas.evidence import CredibilityAssessment, CredibilityLevel, SourceCategory

_CATEGORY_BASE_SCORES: dict[SourceCategory, int] = {
    SourceCategory.PEER_REVIEWED: 70,
    SourceCategory.GOVERNMENT: 68,
    SourceCategory.ACADEMIC: 66,
    SourceCategory.UNIVERSITY: 64,
    SourceCategory.ORGANIZATION: 58,
    SourceCategory.NEWS: 56,
    SourceCategory.UNKNOWN: 38,
    SourceCategory.PERSONAL_BLOG: 28,
}

_REPUTATION_ADJUSTMENTS: dict[str, int] = {
    "high": 14,
    "moderate": 6,
    "unknown": 0,
    "low": -12,
}


def _parse_publication_date(raw_date: str | None) -> datetime | None:
    """Parse common ISO / RFC publication date strings into a UTC datetime."""
    if not raw_date or not raw_date.strip():
        return None
    candidate = raw_date.strip()
    if candidate.endswith("Z"):
        candidate = f"{candidate[:-1]}+00:00"

    try:
        parsed = datetime.fromisoformat(candidate)
    except ValueError:
        for fmt in ("%Y-%m-%d", "%B %d, %Y", "%b %d, %Y", "%d %b %Y"):
            try:
                parsed = datetime.strptime(candidate, fmt)
                break
            except ValueError:
                continue
        else:
            return None

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _score_to_level(score: int) -> CredibilityLevel:
    if score >= 78:
        return CredibilityLevel.HIGH
    if score >= 55:
        return CredibilityLevel.MODERATE
    if score >= 35:
        return CredibilityLevel.LOW
    return CredibilityLevel.VERY_LOW


class CredibilityService:
    """Deterministic scorer converting source metadata into a 0-100 credibility score."""

    def score(
        self,
        *,
        source_category: SourceCategory,
        publication_date: str | None = None,
        is_https: bool = True,
        domain_reputation: str = "unknown",
        duplicate_count: int = 0,
        reference_time: datetime | None = None,
    ) -> CredibilityAssessment:
        """Calculate a deterministic credibility score and explanation.

        Args:
            source_category: Classified ``SourceCategory``.
            publication_date: Reported publication date string, or ``None`` if unavailable.
            is_https: Whether the original URL explicitly uses HTTPS.
            domain_reputation: One of ``high``, ``moderate``, ``unknown``, or ``low``.
            duplicate_count: Number of duplicate occurrences detected for this source.
            reference_time: Optional UTC timestamp for deterministic testing.
        """
        now = (reference_time or datetime.now(timezone.utc)).astimezone(timezone.utc)
        reasons: list[str] = []

        # 1. Category base score
        category_score = _CATEGORY_BASE_SCORES.get(source_category, 38)
        reasons.append(f"Base score {category_score} for category '{source_category.value}'.")

        # 2. Domain reputation adjustment
        reputation_key = domain_reputation.strip().lower()
        reputation_adj = _REPUTATION_ADJUSTMENTS.get(reputation_key, 0)
        reasons.append(
            f"Domain reputation '{reputation_key}' adjustment: {reputation_adj:+d}."
        )

        # 3. HTTPS security signal
        https_adj = 6 if is_https else -8
        reasons.append(
            "HTTPS enabled (+6)." if is_https else "Missing HTTPS transport (-8)."
        )

        # 4. Publication date transparency & recency
        parsed_date = _parse_publication_date(publication_date)
        if publication_date and parsed_date is None:
            date_adj = -3
            reasons.append("Publication date could not be parsed (-3).")
        elif parsed_date is None:
            date_adj = -2
            reasons.append("Publication date unavailable (-2).")
        else:
            age_days = (now - parsed_date).days
            if age_days < -1:
                date_adj = -5
                reasons.append("Publication date appears to be in the future (-5).")
            elif age_days <= 365:
                date_adj = 10
                reasons.append("Recent source published within 1 year (+10).")
            elif age_days <= 365 * 3:
                date_adj = 7
                reasons.append("Source published within 1-3 years (+7).")
            elif age_days <= 365 * 5:
                date_adj = 4
                reasons.append("Source published within 3-5 years (+4).")
            else:
                date_adj = -3
                reasons.append("Older source published more than 5 years ago (-3).")

        # 5. Duplicate count handling (duplicates are NOT independent corroboration)
        safe_dupes = max(0, duplicate_count)
        if safe_dupes >= 3:
            dup_adj = -3
            reasons.append(
                f"Detected {safe_dupes} duplicate copies; no corroboration boost applied (-3)."
            )
        elif safe_dupes > 0:
            dup_adj = 0
            reasons.append(
                f"Detected {safe_dupes} duplicate copy/copies; duplicates do not increase credibility (0)."
            )
        else:
            dup_adj = 0
            reasons.append("No duplicate copies detected (0).")

        raw_total = category_score + reputation_adj + https_adj + date_adj + dup_adj
        final_score = max(0, min(100, raw_total))
        level = _score_to_level(final_score)

        breakdown: dict[str, int | float] = {
            "category_base": category_score,
            "domain_reputation": reputation_adj,
            "https": https_adj,
            "publication_date": date_adj,
            "duplicates": dup_adj,
            "raw_total": raw_total,
            "final_score": final_score,
        }

        return CredibilityAssessment(
            score=final_score,
            confidence_level=level,
            explanation=" ".join(reasons),
            breakdown=breakdown,
        )
