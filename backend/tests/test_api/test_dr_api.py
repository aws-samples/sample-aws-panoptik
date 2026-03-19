"""Tests for DR readiness API endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.dr import (
    DRGap,
    DRGapList,
    DRGrade,
    DRScorecard,
    ResourceDRStatus,
    ServiceDRScore,
)


@pytest.fixture
async def client() -> AsyncClient:
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]


def _sample_scorecard() -> DRScorecard:
    return DRScorecard(
        overall_grade=DRGrade.B,
        overall_score=83.3,
        total_resources=6,
        protected_count=4,
        unprotected_count=2,
        gap_count=3,
        services=[
            ServiceDRScore(
                service_name="RDS",
                resource_count=2,
                protected_count=1,
                unprotected_count=1,
                average_score=83.3,
                grade=DRGrade.B,
            ),
            ServiceDRScore(
                service_name="S3",
                resource_count=2,
                protected_count=2,
                unprotected_count=0,
                average_score=100.0,
                grade=DRGrade.A,
            ),
        ],
        as_of="2026-03-12T00:00:00Z",
    )


def _sample_gap() -> DRGap:
    return DRGap(
        resource_id="db-prod",
        resource_type="AWS::RDS::DBInstance",
        region="us-east-1",
        account_id="123456789012",
        gap_type="Read Replica",
        recommendation="Create a cross-region read replica for DR",
        grade=DRGrade.D,
    )


def _sample_resource_status() -> ResourceDRStatus:
    return ResourceDRStatus(
        resource_id="db-prod",
        resource_type="AWS::RDS::DBInstance",
        region="us-east-1",
        account_id="123456789012",
        backup_enabled=True,
        replication_enabled=False,
        multi_az=True,
        score=66.7,
        grade=DRGrade.D,
        gaps=["Read Replica"],
    )


@pytest.mark.asyncio
async def test_get_scorecard_endpoint(client: AsyncClient) -> None:
    """Test GET /api/dr/scorecard returns scorecard."""
    scorecard = _sample_scorecard()

    with patch(
        "src.api.dr._dr_service.get_scorecard",
        new_callable=AsyncMock,
        return_value=scorecard,
    ):
        response = await client.get("/api/dr/scorecard")

    assert response.status_code == 200
    data = response.json()
    assert data["overall_grade"] == "B"
    assert data["total_resources"] == 6
    assert data["gap_count"] == 3
    assert len(data["services"]) == 2


@pytest.mark.asyncio
async def test_get_gaps_endpoint(client: AsyncClient) -> None:
    """Test GET /api/dr/gaps returns gap list."""
    gap_list = DRGapList(gaps=[_sample_gap()], total=1)

    with patch(
        "src.api.dr._dr_service.get_gaps",
        new_callable=AsyncMock,
        return_value=gap_list,
    ):
        response = await client.get("/api/dr/gaps")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["gaps"]) == 1
    assert data["gaps"][0]["gap_type"] == "Read Replica"
    assert data["gaps"][0]["grade"] == "D"


@pytest.mark.asyncio
async def test_get_resource_dr_status_endpoint(client: AsyncClient) -> None:
    """Test GET /api/dr/resources/{id} returns resource DR status."""
    status = _sample_resource_status()

    with patch(
        "src.api.dr._dr_service.get_resource_status",
        new_callable=AsyncMock,
        return_value=status,
    ):
        response = await client.get("/api/dr/resources/detail?resource_id=db-prod")

    assert response.status_code == 200
    data = response.json()
    assert data["resource_id"] == "db-prod"
    assert data["backup_enabled"] is True
    assert data["replication_enabled"] is False
    assert data["multi_az"] is True
    assert data["grade"] == "D"
    assert data["score"] == 66.7


@pytest.mark.asyncio
async def test_invalid_min_grade_rejected(client: AsyncClient) -> None:
    """Test GET /api/dr/gaps rejects invalid min_grade."""
    response = await client.get("/api/dr/gaps?min_grade=Z")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_scorecard_empty_when_no_data(client: AsyncClient) -> None:
    """Test GET /api/dr/scorecard returns default when no cached data."""
    empty = DRScorecard(as_of="2026-03-12T00:00:00Z")

    with patch(
        "src.api.dr._dr_service.get_scorecard",
        new_callable=AsyncMock,
        return_value=empty,
    ):
        response = await client.get("/api/dr/scorecard")

    assert response.status_code == 200
    data = response.json()
    assert data["overall_grade"] == "A"
    assert data["total_resources"] == 0
    assert data["gap_count"] == 0
