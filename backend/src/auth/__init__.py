"""Auth package — Cognito JWT validation and FastAPI dependencies."""

from src.auth.dependencies import get_current_user, require_auth, require_role

__all__ = ["get_current_user", "require_auth", "require_role"]
