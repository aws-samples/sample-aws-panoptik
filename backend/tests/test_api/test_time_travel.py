"""Tests for time travel API endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.time_travel import DailySnapshot, RegionSnapshot, TimeTravelResponse


@pytest.fixture
async def client() -> AsyncClient:
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]


@pytest.mark.asyncio
async def test_get_region_history(client: AsyncClient) -> None:
    """Test GET /api/regions/history returns time travel data."""
    mock_response = TimeTravelResponse(
        snapshots=[
            DailySnapshot(
                date="2026-03-01",
                regions=[
                    RegionSnapshot(
                        region="us-east-1",
                        resource_count=10,
                        alarm_count=1,
                        health_status="healthy",
                    ),
                ],
            ),
        ],
        start_date="2026-03-01",
        end_date="2026-03-01",
    )

    with patch(
        "src.api.regions._time_travel_service.get_history_range",
        new_callable=AsyncMock,
        return_value=mock_response,
    ):
        response = await client.get("/api/regions/history?days=1")

    assert response.status_code == 200
    data = response.json()
    assert "snapshots" in data
    assert len(data["snapshots"]) == 1
    assert data["snapshots"][0]["date"] == "2026-03-01"
    assert len(data["snapshots"][0]["regions"]) == 1
    assert data["snapshots"][0]["regions"][0]["region"] == "us-east-1"
    assert data["snapshots"][0]["regions"][0]["resource_count"] == 10


@pytest.mark.asyncio
async def test_get_region_history_default_days(client: AsyncClient) -> None:
    """Test GET /api/regions/history defaults to 30 days."""
    mock_response = TimeTravelResponse(snapshots=[], start_date="", end_date="")

    with patch(
        "src.api.regions._time_travel_service.get_history_range",
        new_callable=AsyncMock,
        return_value=mock_response,
    ) as mock_fn:
        response = await client.get("/api/regions/history")

    assert response.status_code == 200
    mock_fn.assert_called_once_with(days=30, account_id=None)


@pytest.mark.asyncio
async def test_get_region_snapshot_by_date(client: AsyncClient) -> None:
    """Test GET /api/regions/history/{date} returns snapshot for specific date."""
    mock_snapshot = DailySnapshot(
        date="2026-03-10",
        regions=[
            RegionSnapshot(
                region="eu-west-1",
                resource_count=5,
                alarm_count=0,
                health_status="healthy",
            ),
        ],
    )

    with patch(
        "src.api.regions._time_travel_service.get_daily_snapshot",
        new_callable=AsyncMock,
        return_value=mock_snapshot,
    ):
        response = await client.get("/api/regions/history/2026-03-10")

    assert response.status_code == 200
    data = response.json()
    assert data["date"] == "2026-03-10"
    assert len(data["regions"]) == 1
    assert data["regions"][0]["region"] == "eu-west-1"


@pytest.mark.asyncio
async def test_get_region_history_with_account_filter(client: AsyncClient) -> None:
    """Test GET /api/regions/history with account_id filter."""
    mock_response = TimeTravelResponse(snapshots=[], start_date="", end_date="")

    with patch(
        "src.api.regions._time_travel_service.get_history_range",
        new_callable=AsyncMock,
        return_value=mock_response,
    ) as mock_fn:
        response = await client.get(
            "/api/regions/history?days=7&account_id=123456789012"
        )

    assert response.status_code == 200
    mock_fn.assert_called_once_with(days=7, account_id="123456789012")
