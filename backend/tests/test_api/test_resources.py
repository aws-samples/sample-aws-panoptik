"""Tests for resource detail API endpoint."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.resource import Resource


@pytest.fixture
async def client() -> AsyncClient:
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]


@pytest.mark.asyncio
async def test_get_resource_found(client: AsyncClient) -> None:
    """Test GET /api/resources/{id} when resource exists."""
    mock_resource = Resource(
        resource_id="i-0abc123",
        resource_type="AWS::EC2::Instance",
        region="us-east-1",
        account_id="123456789012",
        name="test-instance",
        service="EC2",
        status="active",
        arn="arn:aws:ec2:us-east-1:123456789012:instance/i-0abc123",
    )

    with patch(
        "src.api.resources._resource_service.get_resource_detail",
        new_callable=AsyncMock,
        return_value=mock_resource,
    ):
        response = await client.get("/api/resources/detail?resource_id=i-0abc123")

    assert response.status_code == 200
    data = response.json()
    assert data["resource_id"] == "i-0abc123"
    assert data["service"] == "EC2"


@pytest.mark.asyncio
async def test_get_resource_not_found(client: AsyncClient) -> None:
    """Test GET /api/resources/{id} when resource doesn't exist."""
    with patch(
        "src.api.resources._resource_service.get_resource_detail",
        new_callable=AsyncMock,
        return_value=None,
    ):
        response = await client.get("/api/resources/detail?resource_id=nonexistent")

    assert response.status_code == 404
    assert response.json()["detail"] == "Resource not found"
