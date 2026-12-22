"""Deterministic source validation and domain classification service.

Responsibilities:
    - Inspect a source URL and classify its domain into a ``SourceCategory``.
    - Assign a coarse ``CredibilityTier`` and reputation level.
    - Return structured ``SourceMetadata`` with a transparent rule explanation.
    - Perform zero AI reasoning and zero network calls.
"""

from __future__ import annotations

from app.schemas.evidence import CredibilityTier, SourceCategory, SourceMetadata
from app.utils.url_utils import extract_domain, infer_publisher, is_https

_PEER_REVIEWED_DOMAINS: frozenset[str] = frozenset(
    {
        "nature.com",
        "science.org",
        "thelancet.com",
        "nejm.org",
        "bmj.com",
        "jamanetwork.com",
        "cell.com",
        "pnas.org",
        "plos.org",
        "journals.plos.org",
        "pubmed.ncbi.nlm.nih.gov",
        "cochranelibrary.com",
        "ieeexplore.ieee.org",
        "sciencedirect.com",
        "springer.com",
        "link.springer.com",
        "onlinelibrary.wiley.com",
        "academic.oup.com",
        "cambridge.org",
        "tandfonline.com",
    }
)

_ACADEMIC_DOMAINS: frozenset[str] = frozenset(
    {
        "arxiv.org",
        "scholar.google.com",
        "semanticscholar.org",
        "researchgate.net",
        "jstor.org",
        "ssrn.com",
        "biorxiv.org",
        "medrxiv.org",
        "ieee.org",
        "acm.org",
        "dl.acm.org",
    }
)

_HIGH_REPUTATION_NEWS_DOMAINS: frozenset[str] = frozenset(
    {
        "reuters.com",
        "apnews.com",
        "bbc.com",
        "bbc.co.uk",
        "npr.org",
        "pbs.org",
        "nytimes.com",
        "washingtonpost.com",
        "theguardian.com",
        "ft.com",
        "economist.com",
        "wsj.com",
        "bloomberg.com",
        "thehindu.com",
        "indianexpress.com",
    }
)

_GENERAL_NEWS_DOMAINS: frozenset[str] = frozenset(
    {
        "cnn.com",
        "cnbc.com",
        "forbes.com",
        "time.com",
        "newsweek.com",
        "abcnews.go.com",
        "cbsnews.com",
        "nbcnews.com",
        "usatoday.com",
        "hindustantimes.com",
        "timesofindia.indiatimes.com",
        "ndtv.com",
        "aljazeera.com",
        "dw.com",
        "france24.com",
    }
)

_MAJOR_ORG_DOMAINS: frozenset[str] = frozenset(
    {
        "who.int",
        "un.org",
        "unesco.org",
        "unicef.org",
        "worldbank.org",
        "imf.org",
        "oecd.org",
        "ipcc.ch",
        "pewresearch.org",
        "brookings.edu",
        "rand.org",
        "snopes.com",
        "politifact.com",
        "factcheck.org",
        "fullfact.org",
        "altnews.in",
        "boomlive.in",
        "ourworldindata.org",
        "mayoclinic.org",
        "clevelandclinic.org",
    }
)

_PERSONAL_BLOG_DOMAINS: frozenset[str] = frozenset(
    {
        "medium.com",
        "substack.com",
        "blogspot.com",
        "wordpress.com",
        "tumblr.com",
        "wixsite.com",
        "ghost.io",
        "dev.to",
        "hashnode.dev",
        "livejournal.com",
        "weebly.com",
        "notion.site",
    }
)

_GOV_SUFFIXES: tuple[str, ...] = (
    ".gov",
    ".gov.in",
    ".gov.uk",
    ".gov.au",
    ".gov.ca",
    ".gov.sg",
    ".gov.eu",
    ".nic.in",
    ".mil",
    ".europa.eu",
    ".int",
)

_UNIVERSITY_SUFFIXES: tuple[str, ...] = (
    ".edu",
    ".ac.uk",
    ".ac.in",
    ".ac.jp",
    ".ac.au",
    ".edu.au",
    ".edu.in",
    ".edu.sg",
    ".edu.cn",
)


def _matches_domain_set(domain: str, domain_set: frozenset[str]) -> bool:
    return any(domain == entry or domain.endswith(f".{entry}") for entry in domain_set)


def _matches_suffix(domain: str, suffixes: tuple[str, ...]) -> bool:
    return any(domain.endswith(suffix) for suffix in suffixes)


class SourceValidator:
    """Rule-based source classifier producing deterministic SourceMetadata."""

    def validate(self, url: str, *, publisher: str | None = None) -> SourceMetadata:
        """Classify a source URL into category, tier, and reputation level."""
        domain = extract_domain(url)
        https = is_https(url)
        resolved_publisher = (publisher or "").strip() or infer_publisher(url)

        if not domain:
            return SourceMetadata(
                domain="unknown",
                publisher="Unknown",
                category=SourceCategory.UNKNOWN,
                credibility_tier=CredibilityTier.TIER_4,
                is_https=https,
                reputation_level="unknown",
                matched_rule="missing_domain",
                explanation="URL did not contain a valid domain name.",
            )

        if _matches_domain_set(domain, _PEER_REVIEWED_DOMAINS):
            return SourceMetadata(
                domain=domain,
                publisher=resolved_publisher,
                category=SourceCategory.PEER_REVIEWED,
                credibility_tier=CredibilityTier.TIER_1,
                is_https=https,
                reputation_level="high",
                matched_rule="peer_reviewed_domain",
                explanation=f"{domain} matches a recognized peer-reviewed journal or database.",
            )

        if _matches_domain_set(domain, _MAJOR_ORG_DOMAINS):
            return SourceMetadata(
                domain=domain,
                publisher=resolved_publisher,
                category=SourceCategory.ORGANIZATION,
                credibility_tier=CredibilityTier.TIER_1,
                is_https=https,
                reputation_level="high",
                matched_rule="reputable_organization",
                explanation=f"{domain} matches an established international, research, or fact-checking organization.",
            )

        if _matches_suffix(domain, _GOV_SUFFIXES):
            return SourceMetadata(
                domain=domain,
                publisher=resolved_publisher,
                category=SourceCategory.GOVERNMENT,
                credibility_tier=CredibilityTier.TIER_1,
                is_https=https,
                reputation_level="high",
                matched_rule="government_tld",
                explanation=f"{domain} uses an official government or intergovernmental domain.",
            )

        if _matches_domain_set(domain, _ACADEMIC_DOMAINS):
            return SourceMetadata(
                domain=domain,
                publisher=resolved_publisher,
                category=SourceCategory.ACADEMIC,
                credibility_tier=CredibilityTier.TIER_1,
                is_https=https,
                reputation_level="high",
                matched_rule="academic_repository",
                explanation=f"{domain} matches a recognized academic research repository.",
            )

        if _matches_suffix(domain, _UNIVERSITY_SUFFIXES):
            return SourceMetadata(
                domain=domain,
                publisher=resolved_publisher,
                category=SourceCategory.UNIVERSITY,
                credibility_tier=CredibilityTier.TIER_1,
                is_https=https,
                reputation_level="high",
                matched_rule="university_tld",
                explanation=f"{domain} uses an accredited university/academic domain suffix.",
            )

        if _matches_domain_set(domain, _HIGH_REPUTATION_NEWS_DOMAINS):
            return SourceMetadata(
                domain=domain,
                publisher=resolved_publisher,
                category=SourceCategory.NEWS,
                credibility_tier=CredibilityTier.TIER_2,
                is_https=https,
                reputation_level="high",
                matched_rule="high_reputation_news",
                explanation=f"{domain} matches a major editorial news outlet with established standards.",
            )

        if _matches_domain_set(domain, _GENERAL_NEWS_DOMAINS):
            return SourceMetadata(
                domain=domain,
                publisher=resolved_publisher,
                category=SourceCategory.NEWS,
                credibility_tier=CredibilityTier.TIER_2,
                is_https=https,
                reputation_level="moderate",
                matched_rule="general_news",
                explanation=f"{domain} matches a general mainstream news outlet.",
            )

        if _matches_domain_set(domain, _PERSONAL_BLOG_DOMAINS):
            return SourceMetadata(
                domain=domain,
                publisher=resolved_publisher,
                category=SourceCategory.PERSONAL_BLOG,
                credibility_tier=CredibilityTier.TIER_4,
                is_https=https,
                reputation_level="low",
                matched_rule="personal_blog_platform",
                explanation=f"{domain} is a self-publishing or personal blog platform with limited editorial oversight.",
            )

        if domain.endswith(".org"):
            return SourceMetadata(
                domain=domain,
                publisher=resolved_publisher,
                category=SourceCategory.ORGANIZATION,
                credibility_tier=CredibilityTier.TIER_3,
                is_https=https,
                reputation_level="moderate",
                matched_rule="org_tld",
                explanation=f"{domain} uses a '.org' domain; reputation requires independent verification.",
            )

        return SourceMetadata(
            domain=domain,
            publisher=resolved_publisher,
            category=SourceCategory.UNKNOWN,
            credibility_tier=CredibilityTier.TIER_3,
            is_https=https,
            reputation_level="unknown",
            matched_rule="unclassified_domain",
            explanation=f"{domain} is not in the known source registry and is classified as Unknown.",
        )
