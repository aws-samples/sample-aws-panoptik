"""Tag compliance API endpoints."""

from fastapi import APIRouter, Depends, Query, Request

from src.auth.dependencies import get_current_user, validate_account_access
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.tags import NonCompliantResourcesResponse, TagComplianceSummary
from src.services.tag_service import TagService

router = APIRouter(tags=["tags"])

_tag_service = TagService()


@router.get("/tags/compliance", response_model=TagComplianceSummary)
@limiter.limit("30/minute")
async def get_tag_compliance(
    request: Request,
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> TagComplianceSummary:
    """Get tag compliance summary."""
    validate_account_access(_user, account_id)
    return await _tag_service.get_tag_compliance(account_id=account_id)


@router.get("/tags/non-compliant", response_model=NonCompliantResourcesResponse)
@limiter.limit("30/minute")
async def get_non_compliant_resources(
    request: Request,
    account_id: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> NonCompliantResourcesResponse:
    """Get non-compliant resources list."""
    validate_account_access(_user, account_id)
    return await _tag_service.get_non_compliant_resources(
        account_id=account_id,
        limit=limit,
        offset=offset,
    )
