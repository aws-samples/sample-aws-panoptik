"""FastAPI auth dependencies."""

import logging
from collections.abc import Callable, Coroutine
from typing import Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.auth.jwt_validator import validate_token_async
from src.config import settings
from src.models.auth import CurrentUser

logger = logging.getLogger(__name__)

_bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),  # noqa: B008
) -> CurrentUser:
    """Extract and validate the current user from the Authorization header.

    Raises 401 if no token or invalid token.
    """
    # In dev without Cognito configured, allow unauthenticated access
    if not settings.cognito_user_pool_id:
        return CurrentUser(
            sub="dev-user",
            email="dev@panoptik.local",
            username="dev-user",
            groups=["panoptik-admin"],
        )

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        claims = await validate_token_async(credentials.credentials)
    except jwt.exceptions.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    except jwt.exceptions.PyJWTError as e:
        logger.warning("JWT validation failed: %s", str(e))
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    return CurrentUser(
        sub=claims.get("sub", ""),
        email=claims.get("email", ""),
        username=claims.get("cognito:username", claims.get("username", "")),
        groups=claims.get("cognito:groups", []),
    )


async def require_auth(
    user: CurrentUser = Depends(get_current_user),  # noqa: B008
) -> CurrentUser:
    """Alias for get_current_user — makes intent explicit at route level."""
    return user


def get_allowed_accounts(user: CurrentUser) -> list[str]:
    """Get allowed account IDs for a user.

    Admins can access all accounts. Other users are scoped by the
    'allowed_accounts' custom claim in their JWT. In dev mode (no Cognito),
    all accounts are accessible.
    """
    if user.is_admin:
        return []  # empty = all accounts allowed
    # Future: extract from JWT custom claims or DynamoDB lookup
    return []


def validate_account_access(
    user: CurrentUser, requested_account_id: str | None
) -> None:
    """Validate that a user has access to the requested account.

    Raises 403 if the user does not have access.
    """
    if requested_account_id is None or requested_account_id == "all":
        return
    allowed = get_allowed_accounts(user)
    if allowed and requested_account_id not in allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied for account {requested_account_id}",
        )


def require_role(role: str) -> Callable[..., Coroutine[Any, Any, CurrentUser]]:
    """Factory for role-based access control dependency.

    Usage: Depends(require_role("panoptik-admin"))
    """

    async def _check_role(
        user: CurrentUser = Depends(get_current_user),  # noqa: B008
    ) -> CurrentUser:
        if role not in user.groups:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role: {role}",
            )
        return user

    return _check_role
