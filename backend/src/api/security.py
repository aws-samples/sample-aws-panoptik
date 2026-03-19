"""Security API endpoints."""

from fastapi import APIRouter, Depends, Query, Request

from src.auth.dependencies import get_current_user, validate_account_access
from src.middleware.rate_limit import limiter
from src.models.auth import CurrentUser
from src.models.security import SecurityFindingsResponse, SecuritySummary
from src.services.security_service import SecurityService

router = APIRouter(tags=["security"])

_security_service = SecurityService()


@router.get("/security/findings", response_model=SecurityFindingsResponse)
@limiter.limit("30/minute")
async def get_security_findings(
    request: Request,
    account_id: str | None = Query(default=None),
    region: str | None = Query(default=None),
    severity: str | None = Query(default=None),
    source: str | None = Query(default=None, description="Filter by source (Security Hub/GuardDuty)"),
    status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> SecurityFindingsResponse:
    """Get paginated security findings."""
    validate_account_access(_user, account_id)
    return await _security_service.get_findings(
        account_id=account_id,
        region=region,
        severity=severity,
        source=source,
        status=status,
        limit=limit,
        offset=offset,
    )


@router.get("/security/summary", response_model=SecuritySummary)
@limiter.limit("30/minute")
async def get_security_summary(
    request: Request,
    account_id: str | None = Query(default=None),
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> SecuritySummary:
    """Get aggregated security summary."""
    validate_account_access(_user, account_id)
    return await _security_service.get_security_summary(account_id=account_id)
