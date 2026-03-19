"""Tests for tag compliance API endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.tags import (
    NonCompliantResource,
    NonCompliantResourcesResponse,
    TagComplianceSummary,
)


@pytest.fixture
async def client() -> AsyncClient:
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]


@pytest.mark.asyncio
async def test_get_tag_compliance(client: AsyncClient) -> None:
    """Test GET /api/tags/compliance returns compliance summary."""
    mock_compliance = TagComplianceSummary(
        total_resources=100,
        compliant_resources=80,
        compliance_percentage=80.0,
        missing_tags={"Environment": 10, "Team": 15},
    )

    with patch(
        "src.api.tags._tag_service.get_tag_compliance",
        new_callable=AsyncMock,
        return_value=mock_compliance,
    ):
        response = await client.get("/api/tags/compliance")

    assert response.status_code == 200
    data = response.json()
    assert data["total_resources"] == 100
    assert data["compliance_percentage"] == 80.0
    assert data["missing_tags"]["Environment"] == 10


@pytest.mark.asyncio
async def test_get_non_compliant_resources(client: AsyncClient) -> None:
    """Test GET /api/tags/non-compliant returns resources list."""
    mock_response = NonCompliantResourcesResponse(
        resources=[
            NonCompliantResource(
                resource_arn="arn:aws:s3:::bucket-1",
                resource_type="s3",
                region="us-east-1",
                existing_tags={"Name": "bucket-1"},
                missing_tags=["Environment", "Team"],
            ),
        ],
        total=1,
        next_offset=None,
    )

    with patch(
        "src.api.tags._tag_service.get_non_compliant_resources",
        new_callable=AsyncMock,
        return_value=mock_response,
    ):
        response = await client.get("/api/tags/non-compliant")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["resources"][0]["missing_tags"] == ["Environment", "Team"]
