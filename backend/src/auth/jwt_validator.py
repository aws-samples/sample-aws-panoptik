"""Cognito JWT validation using PyJWT + JWKS."""

import logging
import time
from typing import Any

import jwt
from jwt import PyJWKClient

from src.config import settings

logger = logging.getLogger(__name__)

_jwk_client: PyJWKClient | None = None
_jwk_client_created_at: float = 0
_JWKS_REFRESH_INTERVAL = 86400  # 24 hours


def _get_jwks_url() -> str:
    """Build Cognito JWKS URL."""
    return (
        f"https://cognito-idp.{settings.cognito_region}.amazonaws.com/"
        f"{settings.cognito_user_pool_id}/.well-known/jwks.json"
    )


def _get_issuer() -> str:
    """Build expected token issuer URL."""
    return (
        f"https://cognito-idp.{settings.cognito_region}.amazonaws.com/"
        f"{settings.cognito_user_pool_id}"
    )


def _get_jwk_client() -> PyJWKClient:
    """Get or create the PyJWKClient, refreshing if stale."""
    global _jwk_client, _jwk_client_created_at

    now = time.monotonic()
    if _jwk_client is None or (now - _jwk_client_created_at) > _JWKS_REFRESH_INTERVAL:
        _jwk_client = PyJWKClient(_get_jwks_url())
        _jwk_client_created_at = now
        logger.info("JWKS client initialized/refreshed")

    return _jwk_client


def validate_token(token: str) -> dict[str, Any]:
    """Validate a Cognito JWT and return its claims.

    Validates: signature (RS256), expiry, issuer, audience (client_id),
    and token_use (access or id).

    Raises jwt.exceptions.PyJWTError on any validation failure.
    """
    client = _get_jwk_client()

    try:
        signing_key = client.get_signing_key_from_jwt(token)
    except jwt.exceptions.PyJWKClientError:
        # Key not found — force refresh and retry once
        global _jwk_client, _jwk_client_created_at
        _jwk_client = None
        _jwk_client_created_at = 0
        client = _get_jwk_client()
        signing_key = client.get_signing_key_from_jwt(token)

    # Access tokens use "client_id" instead of "aud", so disable aud verification
    # in jwt.decode and manually verify the appropriate claim below.
    claims: dict[str, Any] = jwt.decode(
        token,
        signing_key.key,
        algorithms=["RS256"],
        issuer=_get_issuer(),
        options={
            "verify_exp": True,
            "verify_iss": True,
            "verify_aud": False,
        },
    )

    token_use = claims.get("token_use", "")
    if token_use == "access":
        if claims.get("client_id") != settings.cognito_app_client_id:
            raise jwt.exceptions.InvalidTokenError("Invalid client_id")
    elif token_use == "id":
        if claims.get("aud") != settings.cognito_app_client_id:
            raise jwt.exceptions.InvalidTokenError("Invalid audience")
    else:
        raise jwt.exceptions.InvalidTokenError(f"Invalid token_use: {token_use}")

    return claims


async def validate_token_async(token: str) -> dict[str, Any]:
    """Async wrapper for token validation.

    PyJWKClient uses urllib internally for JWKS fetch, so we call
    validate_token which may block briefly on first call / refresh.
    For production, consider caching JWKS with async httpx.
    """
    return validate_token(token)
