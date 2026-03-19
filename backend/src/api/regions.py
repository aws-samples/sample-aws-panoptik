"""Region API endpoints."""

from fastapi import APIRouter, Depends, Query, Request

from src.auth.dependencies import get_current_user, validate_account_access
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.region import RegionListResponse
from src.models.resource import ResourceListResponse
from src.models.time_travel import DailySnapshot, TimeTravelResponse
from src.services.resource_service import ResourceService
from src.services.time_travel_service import TimeTravelService

router = APIRouter(tags=["regions"])

_resource_service = ResourceService()
_time_travel_service = TimeTravelService()


@router.get("/regions", response_model=RegionListResponse)
@limiter.limit("60/minute")
async def list_regions(
    request: Request,
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> RegionListResponse:
    """Get all AWS regions with resource counts and health status."""
    validate_account_access(_user, account_id)
    regions = await _resource_service.get_regions(account_id=account_id)
    return RegionListResponse(regions=regions)


@router.get("/regions/history", response_model=TimeTravelResponse)
@limiter.limit("30/minute")
async def get_region_history(
    request: Request,
    days: int = Query(default=30, ge=1, le=90),
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> TimeTravelResponse:
    """Get historical region resource counts for the last N days."""
    validate_account_access(_user, account_id)
    return await _time_travel_service.get_history_range(
        days=days, account_id=account_id,
    )


@router.get("/regions/history/{date}", response_model=DailySnapshot)
@limiter.limit("60/minute")
async def get_region_snapshot(
    request: Request,
    date: str,
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> DailySnapshot:
    """Get region resource counts for a specific date (YYYY-MM-DD)."""
    validate_account_access(_user, account_id)
    return await _time_travel_service.get_daily_snapshot(
        date=date, account_id=account_id,
    )


@router.get("/regions/{region}/resources", response_model=ResourceListResponse)
@limiter.limit("60/minute")
async def list_region_resources(
    request: Request,
    region: str,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200, alias="pageSize"),
    service: str | None = Query(default=None),
    status: str | None = Query(default=None),
    account_id: str | None = Query(default=None),
) -> ResourceListResponse:
    """Get paginated resources for a specific region."""
    validate_account_access(_user, account_id)
    return await _resource_service.get_region_resources(
        region=region,
        page=page,
        page_size=page_size,
        service=service,
        status=status,
        account_id=account_id,
    )
