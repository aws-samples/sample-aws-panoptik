"""Accounts API endpoint."""

from fastapi import APIRouter, Depends, Request

from src.auth.dependencies import get_current_user
from src.middleware.rate_limit import limiter
from src.models.account import AccountListResponse, AccountPublicResponse
from src.models.auth import CurrentUser
from src.services.account_service import get_monitored_accounts

router = APIRouter(tags=["accounts"])


@router.get("/accounts", response_model=AccountListResponse)
@limiter.limit("60/minute")
async def list_accounts(
    request: Request,
    _user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> AccountListResponse:
    """Get list of monitored AWS accounts."""
    accounts = get_monitored_accounts()
    public_accounts = [
        AccountPublicResponse(
            account_id=a.account_id,
            name=a.name,
            enabled=a.enabled,
        )
        for a in accounts
    ]
    return AccountListResponse(accounts=public_accounts)
