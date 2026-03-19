"""DR readiness API endpoints."""

from fastapi import APIRouter, Depends, Query, Request

from src.auth.dependencies import get_current_user, validate_account_access
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.dr import (
    DRGapList,
    DRScorecard,
    ResourceDRStatus,
)
from src.services.dr_service import DRService

router = APIRouter(tags=["dr"])

_dr_service = DRService()


@router.get("/dr/scorecard", response_model=DRScorecard)
@limiter.limit("30/minute")
async def get_scorecard(
    request: Request,
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),
) -> DRScorecard:
    """Get DR readiness scorecard."""
    validate_account_access(_user, account_id)
    return await _dr_service.get_scorecard(account_id=account_id)


@router.get("/dr/gaps", response_model=DRGapList)
@limiter.limit("30/minute")
async def get_gaps(
    request: Request,
    account_id: str | None = Query(default=None),
    min_grade: str | None = Query(
        default=None, pattern="^[A-F]$",
        description="Minimum grade threshold (show gaps at or below this grade)",
    ),
    _user: CurrentUser = Depends(get_current_user),
) -> DRGapList:
    """Get DR gap report."""
    validate_account_access(_user, account_id)
    return await _dr_service.get_gaps(
        account_id=account_id, min_grade=min_grade,
    )


@router.get("/dr/resources/detail", response_model=ResourceDRStatus)
@limiter.limit("30/minute")
async def get_resource_dr_status(
    request: Request,
    resource_id: str = Query(...),
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),
) -> ResourceDRStatus:
    """Get DR status for a specific resource."""
    validate_account_access(_user, account_id)
    return await _dr_service.get_resource_status(
        resource_id=resource_id, account_id=account_id,
    )
