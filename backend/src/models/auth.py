"""Authentication Pydantic models."""

from pydantic import BaseModel


class TokenPayload(BaseModel):
    """Decoded JWT token payload from Cognito."""

    sub: str
    email: str = ""
    username: str = ""
    groups: list[str] = []
    token_use: str = ""
    iss: str = ""
    exp: int = 0


class CurrentUser(BaseModel):
    """Current authenticated user extracted from JWT."""

    sub: str
    email: str
    username: str
    groups: list[str] = []

    @property
    def is_admin(self) -> bool:
        """Check if user belongs to admin group."""
        return "panoptik-admin" in self.groups

    @property
    def is_viewer(self) -> bool:
        """Check if user belongs to viewer group."""
        return "panoptik-viewer" in self.groups
