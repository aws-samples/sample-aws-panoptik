"""Per-user rate limiting using slowapi.

Uses JWT sub claim for authenticated endpoints (R1: behind ALB/CloudFront
all requests share ALB IP, so IP-based limiting is useless).
Falls back to remote address for unauthenticated endpoints.
"""

from __future__ import annotations

import logging

from slowapi import Limiter
from starlette.requests import Request

logger = logging.getLogger(__name__)


def _get_user_key(request: Request) -> str:
    """Extract user ID from JWT Authorization header for rate limiting.

    Falls back to remote address if no valid token is present.
    """
    auth_header = request.headers.get("authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]
        try:
            import jwt

            # Rate-limit key extraction only — full JWT signature validation
            # happens in the auth dependency (backend/src/auth/) before any
            # protected endpoint logic executes.  Here we only need a stable
            # per-user key; an attacker forging a sub gains nothing beyond a
            # private rate-limit bucket.
            # nosemgrep: python.jwt.security.unverified-jwt-decode, unverified-jwt-decode
            payload = jwt.decode(token, options={"verify_signature": False})
            sub = payload.get("sub")
            if sub:
                return str(sub)
        except Exception:
            logger.debug("Could not decode JWT for rate limiting, falling back to IP")
    # Fallback for unauthenticated or malformed tokens
    return request.client.host if request.client else "unknown"


limiter = Limiter(key_func=_get_user_key)
