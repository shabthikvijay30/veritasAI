"""REST routes for creating, retrieving, and deleting investigations."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestException
from app.db.session import get_db
from app.schemas.api import (
    CreateInvestigationRequest,
    CreateInvestigationResponse,
    DeleteInvestigationResponse,
)
from app.schemas.investigation import InvestigationDetailDTO
from app.services.investigation_service import (
    InvestigationService,
    get_investigation_service,
)

router = APIRouter(prefix="/investigations", tags=["Investigations"])


def _validate_uuid(investigation_id: str) -> str:
    """Validate that a path parameter is a well-formed UUID string."""
    try:
        return str(uuid.UUID(investigation_id))
    except ValueError as exc:
        raise BadRequestException(
            f"Invalid investigation ID '{investigation_id}'. Expected a valid UUID."
        ) from exc


@router.post(
    "",
    response_model=CreateInvestigationResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start a new fact-checking investigation",
)
async def create_investigation(
    payload: CreateInvestigationRequest,
    db: Session = Depends(get_db),
    service: InvestigationService = Depends(get_investigation_service),
) -> CreateInvestigationResponse:
    """Create an investigation immediately and execute the LangGraph workflow asynchronously."""
    record = service.start_investigation(db, payload.claim, schedule_background=True)
    return CreateInvestigationResponse(
        investigation_id=record.id,
        status=record.status,
        claim=record.claim,
        started_at=record.started_at,
    )


@router.get(
    "/{investigation_id}",
    response_model=InvestigationDetailDTO,
    summary="Retrieve full investigation report",
)
async def get_investigation(
    investigation_id: str,
    db: Session = Depends(get_db),
    service: InvestigationService = Depends(get_investigation_service),
) -> InvestigationDetailDTO:
    """Return full details, evidence items, agent logs, and report for an investigation."""
    valid_id = _validate_uuid(investigation_id)
    return service.get_investigation_detail(db, valid_id)


@router.delete(
    "/{investigation_id}",
    response_model=DeleteInvestigationResponse,
    summary="Delete an investigation",
)
async def delete_investigation(
    investigation_id: str,
    db: Session = Depends(get_db),
    service: InvestigationService = Depends(get_investigation_service),
) -> DeleteInvestigationResponse:
    """Delete an investigation along with its linked evidence and agent logs."""
    valid_id = _validate_uuid(investigation_id)
    deleted = service.remove_investigation(db, valid_id)
    return DeleteInvestigationResponse(investigation_id=valid_id, deleted=deleted)
