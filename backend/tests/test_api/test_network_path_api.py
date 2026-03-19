"""Tests for network path API endpoint."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from src.models.network_path import NetworkPathResponse, PathSegment


@pytest.mark.asyncio
async def test_network_path_endpoint(client: AsyncClient) -> None:
    """Test GET /api/resources/network-path returns result."""
    mock_result = NetworkPathResponse(
        resource_arn="arn:aws:ec2:us-east-1:123456789012:instance/i-001",
        paths=[
            [
                PathSegment(resource_id="vpc-001", resource_type="AWS::EC2::VPC", relationship_type=""),
                PathSegment(resource_id="i-001", resource_type="AWS::EC2::Instance", relationship_type="is_in_vpc"),
            ],
        ],
        depth=2,
    )
    with patch(
        "src.api.resources.get_network_path",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        response = await client.get(
            "/api/resources/network-path"
            "?arn=arn:aws:ec2:us-east-1:123456789012:instance/i-001"
            "&region=us-east-1"
        )

    assert response.status_code == 200
    data = response.json()
    assert data["resource_arn"] == "arn:aws:ec2:us-east-1:123456789012:instance/i-001"
    assert len(data["paths"]) == 1
    assert data["depth"] == 2


@pytest.mark.asyncio
async def test_network_path_invalid_arn(client: AsyncClient) -> None:
    """Test GET /api/resources/network-path with invalid ARN returns 400."""
    response = await client.get(
        "/api/resources/network-path?arn=not-an-arn&region=us-east-1"
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_network_path_empty_paths(client: AsyncClient) -> None:
    """Test GET /api/resources/network-path with no paths returns empty."""
    mock_result = NetworkPathResponse(
        resource_arn="arn:aws:ec2:us-east-1:123456789012:instance/i-missing",
        paths=[],
        depth=0,
    )
    with patch(
        "src.api.resources.get_network_path",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        response = await client.get(
            "/api/resources/network-path"
            "?arn=arn:aws:ec2:us-east-1:123456789012:instance/i-missing"
            "&region=us-east-1"
        )

    assert response.status_code == 200
    data = response.json()
    assert data["paths"] == []
    assert data["depth"] == 0
