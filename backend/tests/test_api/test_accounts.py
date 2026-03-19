"""Tests for accounts API endpoint."""

from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.account import MonitoredAccount


@pytest.fixture
async def client() -> AsyncClient:
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]


@pytest.mark.asyncio
async def test_list_accounts(client: AsyncClient) -> None:
    """Test GET /api/accounts returns account list."""
    mock_accounts = [
        MonitoredAccount(
            account_id="123456789012",
            name="Development",
            role_arn="arn:aws:iam::123456789012:role/PanoptikReadOnly",
            external_id="panoptik-dev-external-id",
            enabled=True,
        ),
    ]

    with patch(
        "src.api.accounts.get_monitored_accounts",
        return_value=mock_accounts,
    ):
        response = await client.get("/api/accounts")

    assert response.status_code == 200
    data = response.json()
    assert "accounts" in data
    assert len(data["accounts"]) == 1
    assert data["accounts"][0]["account_id"] == "123456789012"
    assert data["accounts"][0]["name"] == "Development"


@pytest.mark.asyncio
async def test_list_accounts_empty(client: AsyncClient) -> None:
    """Test GET /api/accounts when no accounts configured."""
    with patch(
        "src.api.accounts.get_monitored_accounts",
        return_value=[],
    ):
        response = await client.get("/api/accounts")

    assert response.status_code == 200
    data = response.json()
    assert data["accounts"] == []
