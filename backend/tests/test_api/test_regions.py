"""Tests for region API endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.region import RegionSummary, ServiceBreakdown


@pytest.fixture
async def client() -> AsyncClient:
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]


@pytest.mark.asyncio
async def test_list_regions(client: AsyncClient) -> None:
    """Test GET /api/regions returns region list."""
    mock_regions = [
        RegionSummary(
            region="us-east-1",
            name="N. Virginia",
            latitude=38.95,
            longitude=-77.45,
            resource_count=5,
            health_status="healthy",
            top_services=[
                ServiceBreakdown(service_name="EC2", resource_count=3, health_status="healthy"),
                ServiceBreakdown(service_name="S3", resource_count=2, health_status="healthy"),
            ],
        ),
    ]

    with patch(
        "src.api.regions._resource_service.get_regions",
        new_callable=AsyncMock,
        return_value=mock_regions,
    ):
        response = await client.get("/api/regions")

    assert response.status_code == 200
    data = response.json()
    assert "regions" in data
    assert len(data["regions"]) == 1
    assert data["regions"][0]["region"] == "us-east-1"
    assert data["regions"][0]["resource_count"] == 5


@pytest.mark.asyncio
async def test_list_region_resources(client: AsyncClient) -> None:
    """Test GET /api/regions/{region}/resources returns paginated list."""
    from src.models.resource import ResourceListResponse, ResourceSummary

    mock_response = ResourceListResponse(
        items=[
            ResourceSummary(
                resource_id="i-123",
                resource_type="AWS::EC2::Instance",
                region="us-east-1",
                account_id="123456789012",
                name="test",
                service="EC2",
                status="active",
            ),
        ],
        total=1,
        page=1,
        page_size=50,
    )

    with patch(
        "src.api.regions._resource_service.get_region_resources",
        new_callable=AsyncMock,
        return_value=mock_response,
    ):
        response = await client.get("/api/regions/us-east-1/resources")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["page"] == 1


@pytest.mark.asyncio
async def test_list_region_resources_with_filters(client: AsyncClient) -> None:
    """Test GET /api/regions/{region}/resources with query filters."""
    from src.models.resource import ResourceListResponse

    mock_response = ResourceListResponse(items=[], total=0, page=1, page_size=50)

    with patch(
        "src.api.regions._resource_service.get_region_resources",
        new_callable=AsyncMock,
        return_value=mock_response,
    ) as mock_fn:
        response = await client.get(
            "/api/regions/us-east-1/resources?service=EC2&status=healthy"
        )

    assert response.status_code == 200
    mock_fn.assert_called_once_with(
        region="us-east-1", page=1, page_size=50, service="EC2", status="healthy",
        account_id=None,
    )


@pytest.mark.asyncio
async def test_list_region_resources_pagination_params(client: AsyncClient) -> None:
    """Test pagination query parameters."""
    from src.models.resource import ResourceListResponse

    mock_response = ResourceListResponse(items=[], total=0, page=2, page_size=10)

    with patch(
        "src.api.regions._resource_service.get_region_resources",
        new_callable=AsyncMock,
        return_value=mock_response,
    ) as mock_fn:
        response = await client.get(
            "/api/regions/us-east-1/resources?page=2&pageSize=10"
        )

    assert response.status_code == 200
    mock_fn.assert_called_once_with(
        region="us-east-1", page=2, page_size=10, service=None, status=None,
        account_id=None,
    )
