"""Cost API endpoints."""

from fastapi import APIRouter, Depends, Query, Request

from src.auth.dependencies import get_current_user, validate_account_access
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.cost import CostSummary, CostTrend
from src.services.cost_service import CostService

router = APIRouter(tags=["costs"])

_cost_service = CostService()


@router.get("/costs/summary", response_model=CostSummary)
@limiter.limit("30/minute")
async def get_cost_summary(
    request: Request,
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> CostSummary:
    """Get aggregated cost summary across all accounts."""
    validate_account_access(_user, account_id)
    return await _cost_service.get_cost_summary(account_id=account_id)


@router.get("/costs/trend", response_model=CostTrend)
@limiter.limit("30/minute")
async def get_cost_trend(
    request: Request,
    period: str = Query(default="30d", pattern="^(7d|14d|30d|90d)$"),
    account_id: str | None = Query(default=None),
    service: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> CostTrend:
    """Get cost trend data points over time, optionally filtered by service."""
    validate_account_access(_user, account_id)
    return await _cost_service.get_cost_trend(period, account_id=account_id, service=service)
