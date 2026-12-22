"""Automatic Claim Categorization service powered by Gemini with deterministic fallback.

Responsibilities:
    - Classify any submitted claim into one of the 15 canonical categories.
    - Validate Gemini's structured response against ``ClaimCategoryName``.
    - Provide fast, deterministic keyword-based fallback when Gemini fails or is unavailable.
    - Cache repeated classifications with a bounded TTL LRU cache.
"""

from __future__ import annotations

import re
import time
from collections import OrderedDict

from pydantic import BaseModel, Field

from app.core.logging import get_logger
from app.schemas.category import ClaimCategory, ClaimCategoryName
from app.services.gemini_client import GeminiClient

logger = get_logger(__name__)

_CATEGORY_SYSTEM_PROMPT = """
You are the Claim Classifier in VeritasAI.
Classify the user's claim into EXACTLY ONE of the allowed categories below:
- Medical & Health
- Food & Nutrition
- Science
- Space & Astronomy
- Technology & AI
- Cybersecurity & Privacy
- Politics
- Geopolitics & Defense
- Economics & Finance
- Business
- Consumer & Product Claims
- Environment & Climate
- Energy & Transportation
- Education
- Crime & Law
- Sports
- Entertainment
- History
- Social Media / Viral Rumor
- General
- Unknown

Return JSON matching the schema with:
- `category`: exact category string from the list above
- `confidence`: float between 0.0 and 1.0
- `reason`: 1 concise sentence explaining why the claim fits this category.
""".strip()

_CATEGORY_PROMPT_TEMPLATE = """
Classify the following claim into one canonical category.

Claim:
{claim}
""".strip()

_CATEGORY_ALIASES: dict[str, ClaimCategoryName] = {
    "medical": ClaimCategoryName.MEDICAL_HEALTH,
    "health": ClaimCategoryName.MEDICAL_HEALTH,
    "medical & health": ClaimCategoryName.MEDICAL_HEALTH,
    "medicine": ClaimCategoryName.MEDICAL_HEALTH,
    "food": ClaimCategoryName.FOOD_NUTRITION,
    "nutrition": ClaimCategoryName.FOOD_NUTRITION,
    "diet": ClaimCategoryName.FOOD_NUTRITION,
    "food & nutrition": ClaimCategoryName.FOOD_NUTRITION,
    "science": ClaimCategoryName.SCIENCE,
    "space": ClaimCategoryName.SPACE_ASTRONOMY,
    "astronomy": ClaimCategoryName.SPACE_ASTRONOMY,
    "space & astronomy": ClaimCategoryName.SPACE_ASTRONOMY,
    "technology": ClaimCategoryName.TECHNOLOGY_AI,
    "tech": ClaimCategoryName.TECHNOLOGY_AI,
    "ai": ClaimCategoryName.TECHNOLOGY_AI,
    "technology & ai": ClaimCategoryName.TECHNOLOGY_AI,
    "cybersecurity": ClaimCategoryName.CYBERSECURITY_PRIVACY,
    "privacy": ClaimCategoryName.CYBERSECURITY_PRIVACY,
    "cybersecurity & privacy": ClaimCategoryName.CYBERSECURITY_PRIVACY,
    "security": ClaimCategoryName.CYBERSECURITY_PRIVACY,
    "politics": ClaimCategoryName.POLITICS,
    "government": ClaimCategoryName.POLITICS,
    "geopolitics": ClaimCategoryName.GEOPOLITICS_DEFENSE,
    "defense": ClaimCategoryName.GEOPOLITICS_DEFENSE,
    "geopolitics & defense": ClaimCategoryName.GEOPOLITICS_DEFENSE,
    "finance": ClaimCategoryName.ECONOMICS_FINANCE,
    "economics": ClaimCategoryName.ECONOMICS_FINANCE,
    "economics & finance": ClaimCategoryName.ECONOMICS_FINANCE,
    "consumer": ClaimCategoryName.CONSUMER_PRODUCT,
    "product": ClaimCategoryName.CONSUMER_PRODUCT,
    "consumer & product claims": ClaimCategoryName.CONSUMER_PRODUCT,
    "environment": ClaimCategoryName.ENVIRONMENT_CLIMATE,
    "climate": ClaimCategoryName.ENVIRONMENT_CLIMATE,
    "environment & climate": ClaimCategoryName.ENVIRONMENT_CLIMATE,
    "energy": ClaimCategoryName.ENERGY_TRANSPORTATION,
    "transportation": ClaimCategoryName.ENERGY_TRANSPORTATION,
    "energy & transportation": ClaimCategoryName.ENERGY_TRANSPORTATION,
    "education": ClaimCategoryName.EDUCATION,
    "crime": ClaimCategoryName.CRIME_LAW,
    "law": ClaimCategoryName.CRIME_LAW,
    "crime & law": ClaimCategoryName.CRIME_LAW,
    "business": ClaimCategoryName.BUSINESS,
    "sports": ClaimCategoryName.SPORTS,
    "sport": ClaimCategoryName.SPORTS,
    "entertainment": ClaimCategoryName.ENTERTAINMENT,
    "history": ClaimCategoryName.HISTORY,
    "social media": ClaimCategoryName.SOCIAL_MEDIA_RUMOR,
    "viral rumor": ClaimCategoryName.SOCIAL_MEDIA_RUMOR,
    "social media / viral rumor": ClaimCategoryName.SOCIAL_MEDIA_RUMOR,
    "general": ClaimCategoryName.GENERAL,
    "unknown": ClaimCategoryName.UNKNOWN,
}

# Ordered by specificity so concrete domains match before broad General fallback.
_KEYWORD_RULES: tuple[tuple[ClaimCategoryName, tuple[str, ...], str], ...] = (
    (
        ClaimCategoryName.MEDICAL_HEALTH,
        (
            "vaccine",
            "vaccines",
            "covid",
            "virus",
            "microchip",
            "blood pressure",
            "heart disease",
            "cancer",
            "diabetes",
            "doctor",
            "hospital",
            "medicine",
            "medication",
            "symptom",
            "clinical trial",
            "health",
            "disease",
            "therapy",
            "aerobic exercise",
            "nutrition",
            "diet",
        ),
        "The claim references medical, health, disease, or clinical concepts.",
    ),
    (
        ClaimCategoryName.CYBERSECURITY_PRIVACY,
        (
            "data breach",
            "ransomware",
            "phishing",
            "malware",
            "zero-day",
            "spyware",
            "encryption",
            "password leak",
            "cyberattack",
            "hacked",
            "hacker",
            "privacy breach",
        ),
        "The claim addresses digital security, data breaches, or privacy threats.",
    ),
    (
        ClaimCategoryName.SPACE_ASTRONOMY,
        (
            "nasa",
            "spacex",
            "mars",
            "phobos",
            "moon landing",
            "asteroid",
            "exoplanet",
            "james webb",
            "hubble",
            "astronaut",
            "galaxy",
            "black hole",
            "orbit",
        ),
        "The claim involves space exploration, astronomy, or celestial bodies.",
    ),
    (
        ClaimCategoryName.FOOD_NUTRITION,
        (
            "coffee",
            "caffeine",
            "sugar",
            "aspartame",
            "superfood",
            "organic food",
            "supplement",
            "vitamin",
            "probiotic",
            "gluten",
            "processed food",
            "fast food",
        ),
        "The claim concerns food, beverages, supplements, or dietary effects.",
    ),
    (
        ClaimCategoryName.ENERGY_TRANSPORTATION,
        (
            "electric vehicle",
            "ev",
            "lithium battery",
            "nuclear power",
            "power grid",
            "aviation",
            "airline",
            "high-speed rail",
            "crude oil",
            "gasoline",
            "charging station",
        ),
        "The claim centers on energy systems, power infrastructure, or transportation.",
    ),
    (
        ClaimCategoryName.GEOPOLITICS_DEFENSE,
        (
            "nato",
            "united nations",
            "sanctions",
            "ceasefire",
            "treaty",
            "border dispute",
            "missile",
            "military",
            "defense budget",
            "diplomatic",
            "embassy",
        ),
        "The claim addresses international relations, defense, or geopolitical affairs.",
    ),
    (
        ClaimCategoryName.CONSUMER_PRODUCT,
        (
            "product recall",
            "fda recall",
            "warranty",
            "defective",
            "counterfeit",
            "scam product",
            "consumer report",
            "ingredients label",
            "side effects of",
        ),
        "The claim makes assertions about consumer goods, recalls, or product safety.",
    ),
    (
        ClaimCategoryName.TECHNOLOGY_AI,
        (
            "ai",
            "artificial intelligence",
            "chatgpt",
            "llm",
            "machine learning",
            "neural network",
            "5g",
            "software",
            "cybersecurity",
            "algorithm",
            "quantum computing",
            "smartphone",
            "apple",
            "microsoft",
            "google",
            "robot",
            "semiconductor",
            "blockchain",
            "crypto",
        ),
        "The claim focuses on technology, computing, or artificial intelligence.",
    ),
    (
        ClaimCategoryName.ECONOMICS_FINANCE,
        (
            "stock",
            "stocks",
            "inflation",
            "gdp",
            "interest rate",
            "federal reserve",
            "central bank",
            "recession",
            "tax",
            "taxes",
            "tariff",
            "currency",
            "bitcoin",
            "bond",
            "mortgage",
            "economy",
            "economic",
            "financial",
        ),
        "The claim addresses financial markets, economic indicators, or fiscal policy.",
    ),
    (
        ClaimCategoryName.POLITICS,
        (
            "election",
            "elections",
            "president",
            "prime minister",
            "parliament",
            "congress",
            "senate",
            "vote",
            "voter",
            "ballot",
            "political",
            "policy",
            "government",
            "minister",
            "campaign",
            "referendum",
        ),
        "The claim pertains to elections, governance, or political institutions.",
    ),
    (
        ClaimCategoryName.ENVIRONMENT_CLIMATE,
        (
            "climate",
            "global warming",
            "carbon",
            "emissions",
            "greenhouse",
            "renewable",
            "solar",
            "glacier",
            "sea level",
            "deforestation",
            "pollution",
            "wildfire",
            "biodiversity",
            "fossil fuel",
        ),
        "The claim concerns climate change, ecology, or environmental impact.",
    ),
    (
        ClaimCategoryName.SCIENCE,
        (
            "physics",
            "chemistry",
            "biology",
            "nasa",
            "mars",
            "phobos",
            "planet",
            "orbit",
            "galaxy",
            "evolution",
            "dna",
            "gene",
            "atom",
            "scientist",
            "experiment",
            "peer-reviewed",
        ),
        "The claim relates to scientific phenomena, space, or empirical research.",
    ),
    (
        ClaimCategoryName.SPORTS,
        (
            "football",
            "soccer",
            "cricket",
            "basketball",
            "nba",
            "nfl",
            "fifa",
            "olympics",
            "world cup",
            "tennis",
            "athlete",
            "championship",
            "tournament",
            "stadium",
        ),
        "The claim involves competitive sports, athletes, or tournaments.",
    ),
    (
        ClaimCategoryName.CRIME_LAW,
        (
            "crime",
            "court",
            "supreme court",
            "lawsuit",
            "verdict",
            "arrested",
            "police",
            "prison",
            "convicted",
            "legislation",
            "statute",
            "illegal",
            "criminal",
            "fbi",
        ),
        "The claim concerns legal proceedings, law enforcement, or criminal statutes.",
    ),
    (
        ClaimCategoryName.BUSINESS,
        (
            "startup",
            "merger",
            "acquisition",
            "ceo",
            "layoffs",
            "revenue",
            "quarterly earnings",
            "supply chain",
            "retail",
            "enterprise",
            "company",
            "corporation",
        ),
        "The claim discusses corporate operations, management, or industry news.",
    ),
    (
        ClaimCategoryName.EDUCATION,
        (
            "university",
            "college",
            "school",
            "students",
            "teachers",
            "curriculum",
            "tuition",
            "scholarship",
            "literacy",
            "academic degree",
            "exam",
        ),
        "The claim relates to schools, universities, or educational policy.",
    ),
    (
        ClaimCategoryName.ENTERTAINMENT,
        (
            "movie",
            "film",
            "actor",
            "actress",
            "celebrity",
            "oscar",
            "grammy",
            "netflix",
            "album",
            "concert",
            "box office",
            "tv show",
            "music video",
        ),
        "The claim centers on film, music, television, or celebrity culture.",
    ),
    (
        ClaimCategoryName.HISTORY,
        (
            "world war",
            "ancient",
            "century",
            "historical",
            "empire",
            "dynasty",
            "archaeology",
            "archaeological",
            "medieval",
            "founded in",
            "treaty of",
        ),
        "The claim makes an assertion about historical events or figures.",
    ),
    (
        ClaimCategoryName.SOCIAL_MEDIA_RUMOR,
        (
            "viral",
            "whatsapp",
            "tiktok",
            "facebook post",
            "forwarded many times",
            "rumor",
            "hoax",
            "conspiracy",
            "secretly",
            "they don't want you to know",
        ),
        "The claim exhibits viral social-media rumor phrasing.",
    ),
)

# Short keywords need word-boundary matching (e.g. 'ai' shouldn't match 'claim').
_WORD_BOUNDARY_KEYWORDS: frozenset[str] = frozenset({"ai", "5g", "ev", "gdp", "tax", "nba", "nfl", "ceo", "fbi", "dna", "nato"})


class _LLMCategoryOutput(BaseModel):
    category: str
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    reason: str


def normalize_category_name(raw_category: str | None) -> ClaimCategoryName:
    """Map an LLM or string category label onto a canonical ``ClaimCategoryName``."""
    if not raw_category or not raw_category.strip():
        return ClaimCategoryName.GENERAL

    cleaned = raw_category.strip()
    for member in ClaimCategoryName:
        if cleaned.lower() == member.value.lower():
            return member

    lowered = cleaned.lower()
    if lowered in _CATEGORY_ALIASES:
        return _CATEGORY_ALIASES[lowered]

    for alias, member in _CATEGORY_ALIASES.items():
        if alias in lowered:
            return member

    return ClaimCategoryName.GENERAL


def keyword_fallback_classify(claim: str) -> ClaimCategory:
    """Classify a claim deterministically using curated keyword rules."""
    lowered = claim.lower().strip()
    if not lowered:
        return ClaimCategory(
            category=ClaimCategoryName.UNKNOWN,
            confidence=0.3,
            reason="Empty claim text could not be classified.",
        )

    for category, keywords, reason in _KEYWORD_RULES:
        for kw in keywords:
            if kw in _WORD_BOUNDARY_KEYWORDS or len(kw) <= 3:
                if re.search(rf"\b{re.escape(kw)}\b", lowered):
                    return ClaimCategory(
                        category=category,
                        confidence=0.78,
                        reason=f"{reason} (matched keyword '{kw}').",
                    )
            elif kw in lowered:
                return ClaimCategory(
                    category=category,
                    confidence=0.78,
                    reason=f"{reason} (matched keyword '{kw}').",
                )

    return ClaimCategory(
        category=ClaimCategoryName.GENERAL,
        confidence=0.6,
        reason="No domain-specific indicators matched; classified as General.",
    )


def category_search_prefix(category: ClaimCategoryName | str | None) -> str:
    """Return a concise search-query prefix for a detected claim category."""
    if not category:
        return ""
    resolved = (
        category
        if isinstance(category, ClaimCategoryName)
        else normalize_category_name(str(category))
    )
    prefixes: dict[ClaimCategoryName, str] = {
        ClaimCategoryName.MEDICAL_HEALTH: "Medical",
        ClaimCategoryName.FOOD_NUTRITION: "Nutrition",
        ClaimCategoryName.SCIENCE: "Science",
        ClaimCategoryName.SPACE_ASTRONOMY: "Astronomy",
        ClaimCategoryName.TECHNOLOGY_AI: "Technology",
        ClaimCategoryName.CYBERSECURITY_PRIVACY: "Cybersecurity",
        ClaimCategoryName.POLITICS: "Politics",
        ClaimCategoryName.GEOPOLITICS_DEFENSE: "Geopolitics",
        ClaimCategoryName.ECONOMICS_FINANCE: "Finance",
        ClaimCategoryName.BUSINESS: "Business",
        ClaimCategoryName.CONSUMER_PRODUCT: "Consumer safety",
        ClaimCategoryName.ENVIRONMENT_CLIMATE: "Climate",
        ClaimCategoryName.ENERGY_TRANSPORTATION: "Energy",
        ClaimCategoryName.EDUCATION: "Education",
        ClaimCategoryName.CRIME_LAW: "Law",
        ClaimCategoryName.SPORTS: "Sports",
        ClaimCategoryName.ENTERTAINMENT: "Entertainment",
        ClaimCategoryName.HISTORY: "History",
        ClaimCategoryName.SOCIAL_MEDIA_RUMOR: "Viral rumor",
        ClaimCategoryName.GENERAL: "",
        ClaimCategoryName.UNKNOWN: "",
    }
    return prefixes.get(resolved, "")


class CategoryService:
    """Classifies claims using Gemini with deterministic fallback and TTL caching."""

    def __init__(
        self,
        *,
        gemini_client: GeminiClient | None = None,
        cache_ttl_seconds: float = 1800.0,
        cache_max_entries: int = 256,
    ) -> None:
        self._gemini_client = gemini_client
        self._cache_ttl = max(0.0, cache_ttl_seconds)
        self._cache_max = max(0, cache_max_entries)
        self._cache: OrderedDict[str, tuple[float, ClaimCategory]] = OrderedDict()

    def _get_gemini(self) -> GeminiClient:
        if self._gemini_client is None:
            self._gemini_client = GeminiClient(timeout_seconds=8.0, max_retries=1)
        return self._gemini_client

    def _get_cached(self, key: str) -> ClaimCategory | None:
        if self._cache_ttl <= 0 or self._cache_max <= 0:
            return None
        entry = self._cache.get(key)
        if entry is None:
            return None
        expires_at, category = entry
        if time.monotonic() > expires_at:
            self._cache.pop(key, None)
            return None
        self._cache.move_to_end(key)
        return category

    def _set_cached(self, key: str, category: ClaimCategory) -> None:
        if self._cache_ttl <= 0 or self._cache_max <= 0:
            return
        self._cache[key] = (time.monotonic() + self._cache_ttl, category)
        self._cache.move_to_end(key)
        while len(self._cache) > self._cache_max:
            self._cache.popitem(last=False)

    async def classify(self, claim: str, *, use_cache: bool = True) -> ClaimCategory:
        """Classify ``claim`` via Gemini, falling back deterministically on failure."""
        cleaned = claim.strip()
        if not cleaned:
            return ClaimCategory(
                category=ClaimCategoryName.UNKNOWN,
                confidence=0.2,
                reason="Claim text is empty.",
            )

        cache_key = cleaned.lower()
        if use_cache:
            cached = self._get_cached(cache_key)
            if cached is not None:
                logger.debug("category_cache_hit", category=cached.category.value)
                return cached

        result: ClaimCategory
        try:
            client = self._get_gemini()
            # Avoid unnecessary Gemini calls if API key is clearly absent.
            if not getattr(client, "_api_key", ""):
                raise RuntimeError("GEMINI_API_KEY is not configured.")

            prompt = _CATEGORY_PROMPT_TEMPLATE.format(claim=cleaned)
            llm_response = await client.generate_structured(
                prompt,
                _LLMCategoryOutput,
                system_instruction=_CATEGORY_SYSTEM_PROMPT,
                temperature=0.0,
            )
            raw = llm_response.data
            if raw is None:
                raise RuntimeError("Gemini returned empty category payload.")

            canonical = normalize_category_name(raw.category)
            confidence = max(0.0, min(1.0, float(raw.confidence)))
            reason = raw.reason.strip() or f"Classified as {canonical.value}."
            result = ClaimCategory(
                category=canonical,
                confidence=confidence,
                reason=reason,
            )
            logger.info(
                "claim_classified_gemini",
                category=result.category.value,
                confidence=result.confidence,
            )
        except Exception as exc:
            result = keyword_fallback_classify(cleaned)
            logger.warning(
                "claim_classified_fallback",
                category=result.category.value,
                confidence=result.confidence,
                fallback_reason=str(exc),
            )

        if use_cache:
            self._set_cached(cache_key, result)
        return result


_default_category_service = CategoryService()


def get_category_service() -> CategoryService:
    """Return the shared CategoryService singleton."""
    return _default_category_service
