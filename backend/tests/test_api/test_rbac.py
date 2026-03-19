"""Tests for RBAC — validate_account_access enforcement."""

from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient
from src.auth.dependencies import get_current_user
from src.main import app
from src.models.auth import CurrentUser


def _make_restricted_user() -> CurrentUser:
    """User with access only to account 111111111111."""
    return CurrentUser(
        sub="restricted-user",
        email="restricted@test.local",
        username="restricted-user",
        groups=["panoptik-viewer"],
    )


@pytest.fixture
async def restricted_client() -> AsyncClient:
    """Client authenticated as a restricted (non-admin) user."""
    user = _make_restricted_user()
    app.dependency_overrides[get_current_user] = lambda: user
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]
    app.dependency_overrides.pop(get_current_user, None)


# Patch get_allowed_accounts to restrict access to only "111111111111"
_ALLOWED_PATCH = patch(
    "src.auth.dependencies.get_allowed_accounts",
    return_value=["111111111111"],
)

ENDPOINTS_WITH_ACCOUNT_ID = [
    "/api/regions",
    "/api/regions/us-east-1/resources",
    "/api/costs/summary",
    "/api/costs/trend?period=30d",
    "/api/security/findings",
    "/api/security/summary",
    "/api/tags/compliance",
    "/api/tags/non-compliant",
]


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", ENDPOINTS_WITH_ACCOUNT_ID)
async def test_unauthorized_account_returns_403(
    restricted_client: AsyncClient, endpoint: str
) -> None:
    """Requesting an account the user does not have access to returns 403."""
    separator = "&" if "?" in endpoint else "?"
    url = f"{endpoint}{separator}account_id=999999999999"

    with _ALLOWED_PATCH:
        response = await restricted_client.get(url)

    assert response.status_code == 403
    assert "Access denied" in response.json()["detail"]


@pytest.mark.asyncio
async def test_authorized_account_does_not_return_403(
    restricted_client: AsyncClient,
) -> None:
    """Requesting an allowed account should NOT return 403."""
    from unittest.mock import AsyncMock

    with (
        _ALLOWED_PATCH,
        patch(
            "src.api.costs._cost_service.get_cost_summary",
            new_callable=AsyncMock,
            return_value={
                "total_daily": 0,
                "total_monthly": 0,
                "by_service": [],
                "by_region": [],
                "as_of": "2025-01-01T00:00:00",
            },
        ),
    ):
        response = await restricted_client.get(
            "/api/costs/summary?account_id=111111111111"
        )

    assert response.status_code == 200
