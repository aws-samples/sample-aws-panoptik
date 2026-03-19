"""Tests for cost API endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.cost import CostByRegion, CostByService, CostSummary, CostTrend


@pytest.fixture
async def client() -> AsyncClient:
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]


@pytest.mark.asyncio
async def test_get_cost_summary(client: AsyncClient) -> None:
    """Test GET /api/costs/summary returns cost data."""
    mock_summary = CostSummary(
        total_daily=42.50,
        total_monthly=1275.00,
        by_service=[CostByService(service_name="Amazon EC2", amount=30.00)],
        by_region=[CostByRegion(region="us-east-1", amount=35.00)],
        as_of="2025-01-01T00:00:00",
    )

    with patch(
        "src.api.costs._cost_service.get_cost_summary",
        new_callable=AsyncMock,
        return_value=mock_summary,
    ):
        response = await client.get("/api/costs/summary")

    assert response.status_code == 200
    data = response.json()
    assert data["total_daily"] == 42.50
    assert data["total_monthly"] == 1275.00
    assert len(data["by_service"]) == 1
    assert data["by_service"][0]["service_name"] == "Amazon EC2"


@pytest.mark.asyncio
async def test_get_cost_trend(client: AsyncClient) -> None:
    """Test GET /api/costs/trend returns trend data."""
    mock_trend = CostTrend(
        period="30d",
        data_points=[],
    )

    with patch(
        "src.api.costs._cost_service.get_cost_trend",
        new_callable=AsyncMock,
        return_value=mock_trend,
    ):
        response = await client.get("/api/costs/trend?period=30d")

    assert response.status_code == 200
    data = response.json()
    assert data["period"] == "30d"


@pytest.mark.asyncio
async def test_get_cost_trend_invalid_period(client: AsyncClient) -> None:
    """Test GET /api/costs/trend rejects invalid period."""
    response = await client.get("/api/costs/trend?period=99d")
    assert response.status_code == 422
