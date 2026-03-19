"""Tests for Capacity planning API endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.capacity import (
    AlertsByUrgency,
    CapacityAlert,
    CapacityAlertList,
    CapacitySummary,
    ForecastDataPoint,
    ForecastResponse,
    UrgencyLevel,
)


@pytest.fixture
async def client() -> AsyncClient:
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]


def _sample_forecast() -> ForecastResponse:
    return ForecastResponse(
        resource_id="i-0abc123",
        resource_type="AWS::EC2::Instance",
        metric_name="CPUUtilization",
        region="us-east-1",
        account_id="123456789012",
        horizon="30d",
        data_points=[
            ForecastDataPoint(timestamp="2026-03-01T00:00:00Z", value=45.0, is_forecast=False),
            ForecastDataPoint(timestamp="2026-03-02T00:00:00Z", value=50.0, is_forecast=False),
            ForecastDataPoint(timestamp="2026-03-03T00:00:00Z", value=55.0, is_forecast=True),
        ],
        threshold=90.0,
        days_until_breach=7.0,
        slope=5.0,
    )


def _sample_alert() -> CapacityAlert:
    return CapacityAlert(
        resource_id="i-0abc123",
        resource_type="AWS::EC2::Instance",
        metric_name="CPUUtilization",
        region="us-east-1",
        account_id="123456789012",
        current_value=75.0,
        threshold=90.0,
        days_until_breach=3.0,
        urgency=UrgencyLevel.CRITICAL,
        recommended_action="Consider upgrading instance type",
        created_at="2026-03-12T00:00:00Z",
    )


@pytest.mark.asyncio
async def test_get_forecast_endpoint(client: AsyncClient) -> None:
    """Test GET /api/capacity/forecast/{resource_id} returns forecast."""
    forecast = _sample_forecast()

    with patch(
        "src.api.capacity._capacity_service.get_forecast",
        new_callable=AsyncMock,
        return_value=forecast,
    ):
        response = await client.get(
            "/api/capacity/forecast?resource_id=i-0abc123&metric=CPUUtilization&horizon=30d"
        )

    assert response.status_code == 200
    data = response.json()
    assert data["resource_id"] == "i-0abc123"
    assert data["metric_name"] == "CPUUtilization"
    assert len(data["data_points"]) == 3
    assert data["threshold"] == 90.0
    assert data["days_until_breach"] == 7.0


@pytest.mark.asyncio
async def test_get_alerts_endpoint(client: AsyncClient) -> None:
    """Test GET /api/capacity/alerts returns alert list."""
    alert_list = CapacityAlertList(alerts=[_sample_alert()], total=1)

    with patch(
        "src.api.capacity._capacity_service.get_alerts",
        new_callable=AsyncMock,
        return_value=alert_list,
    ):
        response = await client.get("/api/capacity/alerts")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["alerts"]) == 1
    assert data["alerts"][0]["urgency"] == "critical"
    assert data["alerts"][0]["days_until_breach"] == 3.0


@pytest.mark.asyncio
async def test_get_summary_endpoint(client: AsyncClient) -> None:
    """Test GET /api/capacity/summary returns summary."""
    summary = CapacitySummary(
        total_alerts=5,
        critical_count=2,
        warning_count=2,
        info_count=1,
        by_urgency=[
            AlertsByUrgency(urgency=UrgencyLevel.CRITICAL, count=2),
            AlertsByUrgency(urgency=UrgencyLevel.WARNING, count=2),
            AlertsByUrgency(urgency=UrgencyLevel.INFO, count=1),
        ],
        as_of="2026-03-12T00:00:00Z",
    )

    with patch(
        "src.api.capacity._capacity_service.get_summary",
        new_callable=AsyncMock,
        return_value=summary,
    ):
        response = await client.get("/api/capacity/summary")

    assert response.status_code == 200
    data = response.json()
    assert data["total_alerts"] == 5
    assert data["critical_count"] == 2
    assert len(data["by_urgency"]) == 3


@pytest.mark.asyncio
async def test_invalid_horizon_rejected(client: AsyncClient) -> None:
    """Test GET /api/capacity/forecast/{id} rejects invalid horizon."""
    response = await client.get(
        "/api/capacity/forecast?resource_id=i-0abc123&horizon=invalid"
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_invalid_min_urgency_rejected(client: AsyncClient) -> None:
    """Test GET /api/capacity/alerts rejects invalid min_urgency."""
    response = await client.get("/api/capacity/alerts?min_urgency=extreme")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_forecast_empty_for_unknown_resource(client: AsyncClient) -> None:
    """Test GET /api/capacity/forecast/{id} returns empty forecast for unknown resource."""
    empty_forecast = ForecastResponse(
        resource_id="i-unknown",
        metric_name="CPUUtilization",
        horizon="30d",
    )

    with patch(
        "src.api.capacity._capacity_service.get_forecast",
        new_callable=AsyncMock,
        return_value=empty_forecast,
    ):
        response = await client.get("/api/capacity/forecast?resource_id=i-unknown")

    assert response.status_code == 200
    data = response.json()
    assert data["resource_id"] == "i-unknown"
    assert len(data["data_points"]) == 0
    assert data["days_until_breach"] is None
