"""Investigation orchestration and persistence service.

Responsibilities:
    - Create persisted investigation records immediately without blocking API calls.
    - Launch the existing Phase 4 LangGraph workflow asynchronously in the background.
    - Persist final verdict, confidence, summary, evidence, agent logs, and structured
      report payload into SQLite using Phase 5 CRUD helpers.
    - Manage investigation status transitions (PENDING -> RUNNING -> COMPLETED/FAILED).
"""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Callable

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.exceptions import DatabaseException, NotFoundException
from app.core.logging import get_logger
from app.db import crud
from app.db.models import Investigation
from app.db.session import SessionLocal
from app.graph import InvestigationState, WorkflowDependencies, run_investigation
from app.schemas.category import ClaimCategory
from app.services.category_service import CategoryService, get_category_service
from app.services.progress_service import ProgressService

_DEFAULT_RUN_INVESTIGATION = run_investigation
from app.schemas.investigation import (
    AgentLogDTO,
    EvidenceRecordDTO,
    InvestigationDetailDTO,
    InvestigationReportPayload,
    InvestigationSummaryDTO,
)
from app.utils.time import utc_now_iso

logger = get_logger(__name__)


class InvestigationService:
    """Service bridging FastAPI routes, SQLite CRUD, and the LangGraph workflow."""

    def __init__(
        self,
        *,
        session_factory: Callable[[], Session] = SessionLocal,
        workflow_dependencies: WorkflowDependencies | None = None,
        progress_service: ProgressService | None = None,
        category_service: CategoryService | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._workflow_dependencies = workflow_dependencies
        self._progress_service = progress_service or ProgressService()
        self._category_service = category_service
        self._active_tasks: set[asyncio.Task[None]] = set()

    def _resolve_category_service(self) -> CategoryService:
        if self._category_service is not None:
            return self._category_service
        if (
            self._workflow_dependencies is not None
            and self._workflow_dependencies.category_service is not None
        ):
            return self._workflow_dependencies.category_service
        return get_category_service()

    async def classify_claim(self, claim: str) -> ClaimCategory:
        """Classify a claim using CategoryService with Gemini + keyword fallback."""
        return await self._resolve_category_service().classify(claim)

    @staticmethod
    def to_summary_dto(record: Investigation) -> InvestigationSummaryDTO:
        """Convert an ORM Investigation row into a compact summary DTO."""
        unique_evidence_count = sum(
            1 for item in record.evidence_items if not item.is_duplicate
        )
        return InvestigationSummaryDTO(
            investigation_id=record.id,
            claim=record.claim,
            normalized_claim=record.normalized_claim,
            status=record.status,
            verdict=record.verdict,
            confidence=record.confidence,
            summary=record.summary,
            category=record.category,
            category_confidence=record.category_confidence,
            category_reason=record.category_reason,
            started_at=record.started_at,
            completed_at=record.completed_at,
            duration_ms=record.duration_ms,
            evidence_count=unique_evidence_count,
        )

    @staticmethod
    def to_detail_dto(record: Investigation) -> InvestigationDetailDTO:
        """Convert an ORM Investigation row into a full report detail DTO."""
        report_payload: InvestigationReportPayload | None = None
        if record.report_json:
            try:
                report_payload = InvestigationReportPayload.model_validate_json(
                    record.report_json
                )
            except Exception as exc:
                logger.warning(
                    "investigation_report_parse_failed",
                    investigation_id=record.id,
                    error=str(exc),
                )

        evidence_dtos = [
            EvidenceRecordDTO.model_validate(item) for item in record.evidence_items
        ]
        log_dtos = [AgentLogDTO.model_validate(entry) for entry in record.agent_logs]

        return InvestigationDetailDTO(
            investigation_id=record.id,
            claim=record.claim,
            normalized_claim=record.normalized_claim,
            status=record.status,
            verdict=record.verdict,
            confidence=record.confidence,
            summary=record.summary,
            category=record.category,
            category_confidence=record.category_confidence,
            category_reason=record.category_reason,
            started_at=record.started_at,
            completed_at=record.completed_at,
            duration_ms=record.duration_ms,
            error_message=record.error_message,
            evidence=evidence_dtos,
            agent_logs=log_dtos,
            report=report_payload,
        )

    def start_investigation(
        self,
        db: Session,
        claim: str,
        *,
        schedule_background: bool = True,
        category_result: ClaimCategory | None = None,
    ) -> Investigation:
        """Create an investigation row immediately and schedule async LangGraph execution."""
        inv_id = str(uuid.uuid4())
        started_at = utc_now_iso()

        try:
            record = crud.create_investigation(
                db,
                investigation_id=inv_id,
                claim=claim,
                status="PENDING",
                started_at=started_at,
                category=category_result.category.value if category_result else None,
                category_confidence=category_result.confidence if category_result else None,
                category_reason=category_result.reason if category_result else None,
            )
            crud.add_single_log(
                db,
                inv_id,
                agent_name="investigation_service",
                status="PENDING",
                message="Investigation queued for asynchronous LangGraph execution.",
                timestamp=started_at,
            )
        except SQLAlchemyError as exc:
            db.rollback()
            logger.exception("investigation_create_db_error", error=str(exc))
            raise DatabaseException("Failed to create investigation record.") from exc

        if schedule_background:
            task = asyncio.create_task(
                self.execute_investigation(inv_id, claim, category_result=category_result)
            )
            self._active_tasks.add(task)
            task.add_done_callback(self._active_tasks.discard)

        return record

    async def execute_investigation(
        self,
        investigation_id: str,
        claim: str,
        *,
        category_result: ClaimCategory | None = None,
    ) -> None:
        """Execute the LangGraph workflow in the background and persist all results."""
        db = self._session_factory()
        try:
            crud.update_investigation(db, investigation_id, status="RUNNING")
            crud.add_single_log(
                db,
                investigation_id,
                agent_name="investigation_service",
                status="RUNNING",
                message="Starting LangGraph multi-agent workflow.",
            )

            logger.info(
                "background_investigation_started",
                investigation_id=investigation_id,
            )
            if run_investigation is not _DEFAULT_RUN_INVESTIGATION:
                state = await run_investigation(
                    claim,
                    investigation_id=investigation_id,
                    dependencies=self._workflow_dependencies,
                )
            else:
                state = await self._progress_service.execute_with_progress(
                    claim,
                    investigation_id=investigation_id,
                    dependencies=self._workflow_dependencies,
                    category_result=category_result,
                )

            self._persist_completed_state(db, state)
            await self._progress_service.publish_completed(state)
            logger.info(
                "background_investigation_completed",
                investigation_id=investigation_id,
                status=state.status.value,
                verdict=state.judge_result.verdict.value if state.judge_result else None,
                duration_ms=state.metadata.duration_ms,
            )
        except Exception as exc:
            db.rollback()
            logger.exception(
                "background_investigation_failed",
                investigation_id=investigation_id,
                error=str(exc),
            )
            try:
                crud.update_investigation(
                    db,
                    investigation_id,
                    status="FAILED",
                    completed_at=utc_now_iso(),
                    error_message=str(exc),
                )
                crud.add_single_log(
                    db,
                    investigation_id,
                    agent_name="investigation_service",
                    status="FAILED",
                    message=f"Investigation execution failed: {exc}",
                )
            except SQLAlchemyError as db_exc:
                db.rollback()
                logger.exception(
                    "background_investigation_failure_persist_error",
                    investigation_id=investigation_id,
                    error=str(db_exc),
                )
            await self._progress_service.publish_failure(investigation_id, str(exc))
        finally:
            db.close()

    def _persist_completed_state(self, db: Session, state: InvestigationState) -> None:
        """Persist evidence, logs, verdict summary, and full report JSON."""
        verdict_obj = state.judge_result
        report_payload = InvestigationReportPayload(
            classification=state.classification,
            support_research=state.support_research,
            opposition_research=state.opposition_research,
            analyst_report=state.analyst_report,
            judge_result=state.judge_result,
            errors=state.errors,
            metadata=state.metadata,
        )

        error_message = state.errors[-1].message if (
            state.status.value == "FAILED" and state.errors
        ) else None

        crud.save_evidence(
            db,
            state.investigation_id,
            state.all_evidence,
            replace_existing=True,
        )
        crud.save_logs(db, state.investigation_id, state.logs)
        crud.update_investigation(
            db,
            state.investigation_id,
            normalized_claim=state.normalized_claim or None,
            status=state.status.value,
            verdict=verdict_obj.verdict.value if verdict_obj else None,
            confidence=verdict_obj.confidence if verdict_obj else None,
            summary=verdict_obj.summary if verdict_obj else None,
            category=state.category,
            category_confidence=state.category_confidence,
            category_reason=state.category_reason,
            completed_at=state.finished_at or utc_now_iso(),
            duration_ms=state.metadata.duration_ms,
            error_message=error_message,
            report_json=report_payload.model_dump_json(),
        )

    def get_investigation_detail(self, db: Session, investigation_id: str) -> InvestigationDetailDTO:
        """Fetch a full investigation report or raise NotFoundException."""
        try:
            record = crud.get_investigation(db, investigation_id)
        except SQLAlchemyError as exc:
            logger.exception("investigation_fetch_db_error", investigation_id=investigation_id)
            raise DatabaseException("Failed to fetch investigation record.") from exc

        if record is None:
            raise NotFoundException(f"Investigation '{investigation_id}' was not found.")
        return self.to_detail_dto(record)

    def list_history(
        self,
        db: Session,
        *,
        limit: int = 20,
        offset: int = 0,
        status: str | None = None,
        verdict: str | None = None,
        category: str | None = None,
        query: str | None = None,
    ) -> tuple[list[InvestigationSummaryDTO], int]:
        """List previous investigations with pagination and optional filters."""
        try:
            rows, total = crud.list_investigations(
                db,
                limit=limit,
                offset=offset,
                status=status,
                verdict=verdict,
                category=category,
                query=query,
            )
        except SQLAlchemyError as exc:
            logger.exception("investigation_history_db_error", error=str(exc))
            raise DatabaseException("Failed to fetch investigation history.") from exc

        return [self.to_summary_dto(row) for row in rows], total

    def remove_investigation(self, db: Session, investigation_id: str) -> bool:
        """Delete an investigation record or raise NotFoundException if absent."""
        try:
            deleted = crud.delete_investigation(db, investigation_id)
        except SQLAlchemyError as exc:
            db.rollback()
            logger.exception("investigation_delete_db_error", investigation_id=investigation_id)
            raise DatabaseException("Failed to delete investigation record.") from exc

        if not deleted:
            raise NotFoundException(f"Investigation '{investigation_id}' was not found.")
        return True

    async def wait_for_active_tasks(self) -> None:
        """Await all currently running background tasks (useful for graceful shutdown/tests)."""
        if self._active_tasks:
            await asyncio.gather(*list(self._active_tasks), return_exceptions=True)


_default_service = InvestigationService()


def get_investigation_service() -> InvestigationService:
    """FastAPI dependency returning the shared InvestigationService instance."""
    return _default_service
