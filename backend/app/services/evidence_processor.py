"""Deterministic evidence normalization, ID generation, and deduplication service.

Responsibilities:
    - Transform normalized ``SearchResponse`` objects into typed ``EvidenceItem`` records.
    - Canonicalize URLs and maintain a ``canonical_url -> evidence_id`` mapping.
    - Detect duplicate sources by canonical URL or normalized title + snippet signature.
    - Assign deterministic sequential IDs (``EVID-001``, ``EVID-002``, ...).
    - Enrich every item using ``SourceValidator`` and ``CredibilityService``.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from app.core.logging import get_logger
from app.schemas.evidence import EvidenceItem, EvidenceStance, ProcessedEvidenceBatch
from app.schemas.search import SearchResponse
from app.services.credibility_service import CredibilityService
from app.services.source_validator import SourceValidator
from app.utils.url_utils import normalize_url

logger = get_logger(__name__)

_WHITESPACE_RE = re.compile(r"\s+")
_PUNCT_RE = re.compile(r"[^\w\s]")


def _text_fingerprint(title: str, snippet: str) -> str:
    """Create a normalized fingerprint for detecting syndicated/identical content."""
    clean_title = _WHITESPACE_RE.sub(" ", _PUNCT_RE.sub("", title.lower())).strip()
    clean_snippet = _WHITESPACE_RE.sub(" ", _PUNCT_RE.sub("", snippet.lower())).strip()[:160]
    return f"{clean_title}::{clean_snippet}" if clean_title or clean_snippet else ""


class EvidenceProcessor:
    """Converts SearchResponse payloads into deduplicated, scored EvidenceItems."""

    def __init__(
        self,
        *,
        source_validator: SourceValidator | None = None,
        credibility_service: CredibilityService | None = None,
    ) -> None:
        self._validator = source_validator or SourceValidator()
        self._credibility = credibility_service or CredibilityService()

    @staticmethod
    def format_evidence_id(index: int) -> str:
        """Format a 1-based integer index as ``EVID-001`` style identifier."""
        return f"EVID-{index:03d}"

    def process_response(
        self,
        response: SearchResponse,
        *,
        stance: EvidenceStance = EvidenceStance.UNKNOWN,
        start_index: int = 1,
        include_duplicates: bool = False,
    ) -> ProcessedEvidenceBatch:
        """Process a single SearchResponse into a deduplicated evidence batch."""
        return self.process_responses(
            [response],
            stance=stance,
            start_index=start_index,
            include_duplicates=include_duplicates,
        )

    def process_responses(
        self,
        responses: Sequence[SearchResponse],
        *,
        stance: EvidenceStance = EvidenceStance.UNKNOWN,
        start_index: int = 1,
        include_duplicates: bool = False,
    ) -> ProcessedEvidenceBatch:
        """Process one or more SearchResponses with unified ID assignment and dedup."""
        unique_items: list[EvidenceItem] = []
        duplicate_items: list[EvidenceItem] = []
        canonical_url_map: dict[str, str] = {}
        fingerprint_map: dict[str, str] = {}
        duplicate_counts: dict[str, int] = {}

        next_index = max(1, start_index)
        total_raw = 0

        for response in responses:
            for result in response.results:
                total_raw += 1
                try:
                    canonical_url = normalize_url(result.url)
                except ValueError as exc:
                    logger.warning(
                        "evidence_skip_invalid_url",
                        url=result.url,
                        error=str(exc),
                    )
                    continue

                source_meta = self._validator.validate(result.url)
                fingerprint = _text_fingerprint(result.title, result.content)

                duplicate_of: str | None = canonical_url_map.get(canonical_url)
                if duplicate_of is None and fingerprint and len(fingerprint) > 25:
                    duplicate_of = fingerprint_map.get(fingerprint)

                if duplicate_of is not None:
                    duplicate_counts[duplicate_of] = duplicate_counts.get(duplicate_of, 0) + 1
                    assessment = self._credibility.score(
                        source_category=source_meta.category,
                        publication_date=result.published_date,
                        is_https=source_meta.is_https,
                        domain_reputation=source_meta.reputation_level,
                        duplicate_count=duplicate_counts[duplicate_of],
                    )
                    dup_id = f"{duplicate_of}-DUP{duplicate_counts[duplicate_of]}"
                    duplicate_items.append(
                        EvidenceItem(
                            evidence_id=dup_id,
                            title=result.title,
                            url=result.url,
                            canonical_url=canonical_url,
                            publisher=source_meta.publisher,
                            publication_date=result.published_date,
                            retrieved_date=response.retrieved_at,
                            snippet=result.content,
                            source_type=source_meta.category,
                            credibility_level=assessment.confidence_level,
                            credibility_score=assessment.score,
                            query=result.query,
                            stance=stance,
                            is_duplicate=True,
                            duplicate_of=duplicate_of,
                            source_metadata=source_meta,
                            credibility_explanation=assessment.explanation,
                        )
                    )
                    continue

                evidence_id = self.format_evidence_id(next_index)
                next_index += 1
                canonical_url_map[canonical_url] = evidence_id
                if fingerprint and len(fingerprint) > 25:
                    fingerprint_map[fingerprint] = evidence_id

                assessment = self._credibility.score(
                    source_category=source_meta.category,
                    publication_date=result.published_date,
                    is_https=source_meta.is_https,
                    domain_reputation=source_meta.reputation_level,
                    duplicate_count=0,
                )

                unique_items.append(
                    EvidenceItem(
                        evidence_id=evidence_id,
                        title=result.title,
                        url=result.url,
                        canonical_url=canonical_url,
                        publisher=source_meta.publisher,
                        publication_date=result.published_date,
                        retrieved_date=response.retrieved_at,
                        snippet=result.content,
                        source_type=source_meta.category,
                        credibility_level=assessment.confidence_level,
                        credibility_score=assessment.score,
                        query=result.query,
                        stance=stance,
                        is_duplicate=False,
                        duplicate_of=None,
                        source_metadata=source_meta,
                        credibility_explanation=assessment.explanation,
                    )
                )

        # Re-score primary items that had duplicates observed later in the batch.
        if duplicate_counts:
            for idx, item in enumerate(unique_items):
                dupes = duplicate_counts.get(item.evidence_id, 0)
                if dupes > 0 and item.source_metadata is not None:
                    updated = self._credibility.score(
                        source_category=item.source_type,
                        publication_date=item.publication_date,
                        is_https=item.source_metadata.is_https,
                        domain_reputation=item.source_metadata.reputation_level,
                        duplicate_count=dupes,
                    )
                    unique_items[idx] = item.model_copy(
                        update={
                            "credibility_score": updated.score,
                            "credibility_level": updated.confidence_level,
                            "credibility_explanation": updated.explanation,
                        }
                    )

        output_items = unique_items + duplicate_items if include_duplicates else unique_items
        return ProcessedEvidenceBatch(
            items=output_items,
            duplicates=duplicate_items,
            canonical_url_map=canonical_url_map,
            duplicate_count=len(duplicate_items),
            total_raw=total_raw,
            total_unique=len(unique_items),
        )
