"""Tests for FinOps API endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.finops import (
    DismissResponse,
    FinOpsSummary,
    Recommendation,
    RecommendationList,
    RecommendationType,
    RiskLevel,
    SavingsByType,
)


@pytest.fixture
async def client() -> AsyncClient:
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]


def _sample_rec() -> Recommendation:
    return Recommendation(
        id="rec-abc123",
        type=RecommendationType.RIGHT_SIZING,
        resource_id="i-0abc123",
        resource_arn="arn:aws:ec2:us-east-1:123456789012:instance/i-0abc123",
        resource_type="EC2 Instance",
        region="us-east-1",
        current_cost=145.20,
        estimated_savings=72.60,
        risk_level=RiskLevel.LOW,
        recommended_action="Downsize from m5.xlarge to m5.large",
        current_config={"instance_type": "m5.xlarge"},
        recommended_config={"instance_type": "m5.large"},
        source="compute-optimizer",
        account_id="123456789012",
        dismissed=False,
        created_at="2026-03-11T00:00:00Z",
    )


@pytest.mark.asyncio
async def test_list_recommendations(client: AsyncClient) -> None:
    """Test GET /api/finops/recommendations returns list."""
    mock_list = RecommendationList(
        recommendations=[_sample_rec()],
        total=1,
        filtered_total=1,
    )

    with patch(
        "src.api.finops._finops_service.get_recommendations",
        new_callable=AsyncMock,
        return_value=mock_list,
    ):
        response = await client.get("/api/finops/recommendations")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["recommendations"]) == 1
    assert data["recommendations"][0]["id"] == "rec-abc123"
    assert data["recommendations"][0]["type"] == "right-sizing"


@pytest.mark.asyncio
async def test_list_recommendations_with_type_filter(client: AsyncClient) -> None:
    """Test GET /api/finops/recommendations?type=idle."""
    mock_list = RecommendationList(recommendations=[], total=0, filtered_total=0)

    with patch(
        "src.api.finops._finops_service.get_recommendations",
        new_callable=AsyncMock,
        return_value=mock_list,
    ) as mock_get:
        response = await client.get("/api/finops/recommendations?type=idle")

    assert response.status_code == 200
    mock_get.assert_called_once_with(
        type_filter="idle",
        min_savings=None,
        sort_by="savings",
        sort_order="desc",
        account_id=None,
    )


@pytest.mark.asyncio
async def test_get_recommendation_detail(client: AsyncClient) -> None:
    """Test GET /api/finops/recommendations/{id} returns detail."""
    rec = _sample_rec()

    with patch(
        "src.api.finops._finops_service.get_recommendation_detail",
        new_callable=AsyncMock,
        return_value=rec,
    ):
        response = await client.get("/api/finops/recommendations/rec-abc123")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == "rec-abc123"
    assert data["estimated_savings"] == 72.60


@pytest.mark.asyncio
async def test_get_recommendation_not_found(client: AsyncClient) -> None:
    """Test GET /api/finops/recommendations/{id} returns 404."""
    with patch(
        "src.api.finops._finops_service.get_recommendation_detail",
        new_callable=AsyncMock,
        return_value=None,
    ):
        response = await client.get("/api/finops/recommendations/rec-missing")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_dismiss_recommendation(client: AsyncClient) -> None:
    """Test POST /api/finops/recommendations/{id}/dismiss."""
    mock_resp = DismissResponse(id="rec-abc123", dismissed=True)

    with patch(
        "src.api.finops._finops_service.dismiss_recommendation",
        new_callable=AsyncMock,
        return_value=mock_resp,
    ):
        response = await client.post(
            "/api/finops/recommendations/rec-abc123/dismiss?account_id=123456789012"
        )

    assert response.status_code == 200
    data = response.json()
    assert data["dismissed"] is True


@pytest.mark.asyncio
async def test_get_summary(client: AsyncClient) -> None:
    """Test GET /api/finops/summary returns summary."""
    mock_summary = FinOpsSummary(
        total_potential_savings=4567.89,
        realized_savings=1200.00,
        recommendation_count=42,
        by_type=[
            SavingsByType(
                type=RecommendationType.RIGHT_SIZING, count=15, savings=2100.0
            ),
        ],
        as_of="2026-03-11T12:00:00Z",
    )

    with patch(
        "src.api.finops._finops_service.get_summary",
        new_callable=AsyncMock,
        return_value=mock_summary,
    ):
        response = await client.get("/api/finops/summary")

    assert response.status_code == 200
    data = response.json()
    assert data["total_potential_savings"] == 4567.89
    assert data["recommendation_count"] == 42
    assert len(data["by_type"]) == 1


@pytest.mark.asyncio
async def test_invalid_sort_by_rejected(client: AsyncClient) -> None:
    """Test GET /api/finops/recommendations rejects invalid sort_by."""
    response = await client.get("/api/finops/recommendations?sort_by=invalid")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_invalid_sort_order_rejected(client: AsyncClient) -> None:
    """Test GET /api/finops/recommendations rejects invalid sort_order."""
    response = await client.get("/api/finops/recommendations?sort_order=random")
    assert response.status_code == 422
