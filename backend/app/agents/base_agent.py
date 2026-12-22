"""Abstract BaseAgent shared by all VeritasAI specialized agents.

Responsibilities:
    - Compose Phase 2 infrastructure services (GeminiClient, SearchService,
      EvidenceProcessor, SourceValidator, CredibilityService).
    - Provide prompt rendering, text generation, and Pydantic structured generation
      with validation-retry handling, timeouts/retries inherited from GeminiClient,
      and structured logging.
    - Provide deterministic evidence-grounding validators that strip fabricated
      Evidence IDs and resolve canonical URLs strictly from the retrieved registry.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from typing import Any, TypeVar

from pydantic import BaseModel

from app.core.exceptions import GeminiInvalidResponseException
from app.core.logging import get_logger
from app.schemas.agent import AgentResponse, ConfidenceLevel
from app.schemas.ai import LLMResponse
from app.schemas.debate import AgentRole, EvidenceReference
from app.schemas.evidence import EvidenceItem, EvidenceStance, ProcessedEvidenceBatch
from app.schemas.search import SearchConfig
from app.services.credibility_service import CredibilityService
from app.services.evidence_processor import EvidenceProcessor
from app.services.gemini_client import GeminiClient
from app.services.search_service import SearchService
from app.services.source_validator import SourceValidator

logger = get_logger(__name__)

TModel = TypeVar("TModel", bound=BaseModel)


def confidence_to_level(confidence: float) -> ConfidenceLevel:
    """Map a normalized [0.0, 1.0] confidence value to a discrete ConfidenceLevel."""
    if confidence >= 0.78:
        return ConfidenceLevel.HIGH
    if confidence >= 0.55:
        return ConfidenceLevel.MODERATE
    if confidence >= 0.30:
        return ConfidenceLevel.LOW
    return ConfidenceLevel.VERY_LOW


class BaseAgent(ABC):
    """Abstract base class for reusable, LangGraph-ready VeritasAI agents.

    Subclasses never issue raw HTTP calls and never access Gemini or Tavily directly;
    all external calls flow through the injected Phase 2 services.
    """

    role: AgentRole

    def __init__(
        self,
        *,
        gemini_client: GeminiClient | None = None,
        search_service: SearchService | None = None,
        evidence_processor: EvidenceProcessor | None = None,
        source_validator: SourceValidator | None = None,
        credibility_service: CredibilityService | None = None,
        temperature: float = 0.15,
        max_validation_retries: int = 1,
    ) -> None:
        self.gemini_client = gemini_client or GeminiClient()
        self.source_validator = source_validator or SourceValidator()
        self.credibility_service = credibility_service or CredibilityService()
        self.evidence_processor = evidence_processor or EvidenceProcessor(
            source_validator=self.source_validator,
            credibility_service=self.credibility_service,
        )
        self.search_service = search_service or SearchService()
        self.temperature = temperature
        self.max_validation_retries = max(0, max_validation_retries)

    @staticmethod
    def render_prompt(template: str, **context: Any) -> str:
        """Render a prompt template safely with provided keyword context."""
        return template.format(**context).strip()

    async def generate(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> LLMResponse[None]:
        """Generate plain text through the shared GeminiClient."""
        logger.info("agent_generate_text", agent_role=self.role.value)
        return await self.gemini_client.generate_text(
            prompt,
            system_instruction=system_instruction,
            temperature=self.temperature if temperature is None else temperature,
            max_output_tokens=max_output_tokens,
        )

    async def generate_structured(
        self,
        prompt: str,
        response_model: type[TModel],
        *,
        system_instruction: str | None = None,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
        max_validation_retries: int | None = None,
    ) -> LLMResponse[TModel]:
        """Generate a Pydantic-validated response with retry on invalid JSON/schema."""
        retries = (
            self.max_validation_retries
            if max_validation_retries is None
            else max(0, max_validation_retries)
        )
        last_error: GeminiInvalidResponseException | None = None

        for attempt in range(1, retries + 2):
            try:
                logger.info(
                    "agent_generate_structured",
                    agent_role=self.role.value,
                    schema=response_model.__name__,
                    attempt=attempt,
                )
                return await self.gemini_client.generate_structured(
                    prompt,
                    response_model,
                    system_instruction=system_instruction,
                    temperature=self.temperature if temperature is None else temperature,
                    max_output_tokens=max_output_tokens,
                )
            except GeminiInvalidResponseException as exc:
                last_error = exc
                logger.warning(
                    "agent_structured_validation_retry",
                    agent_role=self.role.value,
                    schema=response_model.__name__,
                    attempt=attempt,
                    error=exc.message,
                )
                if attempt > retries:
                    raise

        if last_error is not None:
            raise last_error
        raise RuntimeError(f"Structured generation failed unexpectedly for {self.role.value}.")

    def validate_output(
        self,
        output: TModel,
        *,
        allowed_evidence_ids: set[str] | None = None,
    ) -> tuple[TModel, list[str]]:
        """Validate agent output invariants and return ``(validated_output, warnings)``.

        Subclasses can extend or call this method to enforce evidence-grounding rules.
        """
        warnings: list[str] = []
        if allowed_evidence_ids is not None and hasattr(output, "evidence_ids"):
            raw_ids = getattr(output, "evidence_ids")
            if isinstance(raw_ids, list):
                valid_ids, id_warnings = self.sanitize_evidence_ids(raw_ids, allowed_evidence_ids)
                warnings.extend(id_warnings)
                output = output.model_copy(update={"evidence_ids": valid_ids})
        return output, warnings

    @staticmethod
    def build_evidence_map(evidence_items: Sequence[EvidenceItem]) -> dict[str, EvidenceItem]:
        """Index EvidenceItems by their exact ``evidence_id``."""
        return {item.evidence_id: item for item in evidence_items}

    @staticmethod
    def sanitize_evidence_references(
        references: Sequence[EvidenceReference],
        evidence_map: dict[str, EvidenceItem],
    ) -> tuple[list[EvidenceReference], list[str]]:
        """Keep only references whose IDs exist in ``evidence_map`` and resolve canonical URLs."""
        valid_refs: list[EvidenceReference] = []
        seen_ids: set[str] = set()
        warnings: list[str] = []

        for ref in references:
            evid_id = ref.evidence_id.strip()
            if evid_id not in evidence_map:
                warnings.append(f"Dropped ungrounded/fabricated citation ID: '{evid_id}'.")
                continue
            if evid_id in seen_ids:
                continue
            seen_ids.add(evid_id)
            item = evidence_map[evid_id]
            valid_refs.append(
                ref.model_copy(
                    update={
                        "evidence_id": evid_id,
                        "source_url": item.canonical_url,
                    }
                )
            )

        return valid_refs, warnings

    @staticmethod
    def sanitize_evidence_ids(
        evidence_ids: Sequence[str],
        allowed_evidence_ids: set[str],
    ) -> tuple[list[str], list[str]]:
        """Deduplicate Evidence IDs and strip any ID absent from ``allowed_evidence_ids``."""
        valid: list[str] = []
        seen: set[str] = set()
        warnings: list[str] = []

        for raw_id in evidence_ids:
            cleaned = raw_id.strip()
            if cleaned not in allowed_evidence_ids:
                warnings.append(f"Dropped unknown Evidence ID: '{cleaned}'.")
                continue
            if cleaned not in seen:
                seen.add(cleaned)
                valid.append(cleaned)

        return valid, warnings

    async def gather_evidence(
        self,
        queries: Sequence[str],
        *,
        stance: EvidenceStance,
        search_config: SearchConfig | None = None,
        start_index: int = 1,
    ) -> ProcessedEvidenceBatch:
        """Search via SearchService and convert results via EvidenceProcessor."""
        responses = await self.search_service.search_many(queries, config=search_config)
        return self.evidence_processor.process_responses(
            responses,
            stance=stance,
            start_index=start_index,
            include_duplicates=True,
        )

    @abstractmethod
    async def run(self, *args: Any, **kwargs: Any) -> AgentResponse[Any]:
        """Execute the agent's primary task and return a typed AgentResponse."""
