"""REST route for listing previous investigations (history)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.api import InvestigationHistoryResponse
from app.services.investigation_service import (
    InvestigationService,
    get_investigation_service,
)

router = APIRouter(prefix="/investigations", tags=["History"])


@router.get(
    "",
    response_model=InvestigationHistoryResponse,
    summary="List previous investigations",
)
async def list_investigation_history(
    limit: int = Query(default=20, ge=1, le=100, description="Maximum items to return."),
    offset: int = Query(default=0, ge=0, description="Pagination offset."),
    status: str | None = Query(default=None, description="Filter by workflow status."),
    verdict: str | None = Query(default=None, description="Filter by final verdict."),
    category: str | None = Query(default=None, description="Filter by detected claim category."),
    q: str | None = Query(default=None, description="Case-insensitive claim search term."),
    db: Session = Depends(get_db),
    service: InvestigationService = Depends(get_investigation_service),
) -> InvestigationHistoryResponse:
    """Return paginated investigation history ordered newest-first."""
    items, total = service.list_history(
        db,
        limit=limit,
        offset=offset,
        status=status,
        verdict=verdict,
        category=category,
        query=q,
    )
    return InvestigationHistoryResponse(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
    )
