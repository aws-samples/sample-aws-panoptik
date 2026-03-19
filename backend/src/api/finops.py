"""FinOps API endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status

from src.auth.dependencies import get_current_user, validate_account_access
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.finops import (
    DismissResponse,
    FinOpsSummary,
    Recommendation,
    RecommendationList,
)
from src.services.finops_service import FinOpsService

router = APIRouter(tags=["finops"])

_finops_service = FinOpsService()


@router.get("/finops/recommendations", response_model=RecommendationList)
@limiter.limit("30/minute")
async def list_recommendations(
    request: Request,
    type: str | None = Query(  # noqa: A002
        default=None, description="Filter by type: right-sizing, idle, ri-sp"
    ),
    min_savings: float | None = Query(default=None, ge=0, description="Minimum estimated savings"),
    sort_by: str = Query(default="savings", pattern="^(savings|risk|type)$"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),
) -> RecommendationList:
    """List FinOps recommendations with filtering and sorting."""
    validate_account_access(_user, account_id)
    return await _finops_service.get_recommendations(
        type_filter=type,
        min_savings=min_savings,
        sort_by=sort_by,
        sort_order=sort_order,
        account_id=account_id,
    )


@router.get("/finops/recommendations/{recommendation_id}", response_model=Recommendation)
@limiter.limit("30/minute")
async def get_recommendation(
    request: Request,
    recommendation_id: str,
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),
) -> Recommendation:
    """Get a single recommendation by ID."""
    validate_account_access(_user, account_id)
    rec = await _finops_service.get_recommendation_detail(
        recommendation_id, account_id=account_id
    )
    if rec is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Recommendation {recommendation_id} not found",
        )
    return rec


@router.post("/finops/recommendations/{recommendation_id}/dismiss", response_model=DismissResponse)
@limiter.limit("30/minute")
async def dismiss_recommendation(
    request: Request,
    recommendation_id: str,
    account_id: str = Query(description="Account ID for the recommendation"),
    _user: CurrentUser = Depends(get_current_user),
) -> DismissResponse:
    """Dismiss a recommendation."""
    validate_account_access(_user, account_id)
    return await _finops_service.dismiss_recommendation(recommendation_id, account_id)


@router.get("/finops/summary", response_model=FinOpsSummary)
@limiter.limit("30/minute")
async def get_summary(
    request: Request,
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),
) -> FinOpsSummary:
    """Get aggregated FinOps savings summary."""
    validate_account_access(_user, account_id)
    return await _finops_service.get_summary(account_id=account_id)
