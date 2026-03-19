"""Capacity planning API endpoints."""

from fastapi import APIRouter, Depends, Query, Request

from src.auth.dependencies import get_current_user, validate_account_access
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.capacity import (
    CapacityAlertList,
    CapacitySummary,
    ForecastResponse,
)
from src.services.capacity_service import CapacityService

router = APIRouter(tags=["capacity"])

_capacity_service = CapacityService()


@router.get("/capacity/forecast", response_model=ForecastResponse)
@limiter.limit("30/minute")
async def get_forecast(
    request: Request,
    resource_id: str = Query(...),
    metric: str = Query(default="CPUUtilization", description="CloudWatch metric name"),
    horizon: str = Query(default="30d", pattern="^(7d|30d|90d)$"),
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),
) -> ForecastResponse:
    """Get capacity forecast for a resource metric."""
    validate_account_access(_user, account_id)
    return await _capacity_service.get_forecast(
        resource_id=resource_id,
        metric=metric,
        horizon=horizon,
        account_id=account_id,
    )


@router.get("/capacity/alerts", response_model=CapacityAlertList)
@limiter.limit("30/minute")
async def get_alerts(
    request: Request,
    account_id: str | None = Query(default=None),
    min_urgency: str | None = Query(
        default=None, pattern="^(critical|warning|info)$",
        description="Minimum urgency level",
    ),
    _user: CurrentUser = Depends(get_current_user),
) -> CapacityAlertList:
    """Get capacity alerts sorted by urgency."""
    validate_account_access(_user, account_id)
    return await _capacity_service.get_alerts(
        account_id=account_id, min_urgency=min_urgency,
    )


@router.get("/capacity/summary", response_model=CapacitySummary)
@limiter.limit("30/minute")
async def get_summary(
    request: Request,
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),
) -> CapacitySummary:
    """Get capacity alert summary."""
    validate_account_access(_user, account_id)
    return await _capacity_service.get_summary(account_id=account_id)
