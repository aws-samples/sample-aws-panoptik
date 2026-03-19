"""Tests for resource detail endpoints: metrics, alarms, security-groups, dependencies."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.alarm import Alarm
from src.models.graph import DependencyGraph, GraphEdge, GraphNode
from src.models.metrics import MetricsResponse
from src.models.resource import Resource
from src.models.security_group import SecurityGroupResponse


@pytest.fixture
async def client() -> AsyncClient:
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]


def _mock_resource() -> Resource:
    return Resource(
        resource_id="i-0abc123",
        resource_type="AWS::EC2::Instance",
        region="us-east-1",
        account_id="123456789012",
        name="test-instance",
        service="EC2",
        status="active",
    )


@pytest.mark.asyncio
async def test_get_resource_metrics(client: AsyncClient) -> None:
    """Test GET /api/resources/{id}/metrics returns metrics."""
    mock_metrics = MetricsResponse(
        resource_id="i-0abc123",
        resource_type="AWS::EC2::Instance",
        period="1h",
        series=[],
    )

    with (
        patch(
            "src.api.resources._resource_service.get_resource_detail",
            new_callable=AsyncMock,
            return_value=_mock_resource(),
        ),
        patch(
            "src.api.resources._metrics_service.get_resource_metrics",
            new_callable=AsyncMock,
            return_value=mock_metrics,
        ),
    ):
        response = await client.get("/api/resources/metrics?resource_id=i-0abc123&period=1h")

    assert response.status_code == 200
    data = response.json()
    assert data["resource_id"] == "i-0abc123"
    assert data["period"] == "1h"


@pytest.mark.asyncio
async def test_get_resource_metrics_not_found(client: AsyncClient) -> None:
    """Test GET /api/resources/{id}/metrics returns 404 if resource missing."""
    with patch(
        "src.api.resources._resource_service.get_resource_detail",
        new_callable=AsyncMock,
        return_value=None,
    ):
        response = await client.get("/api/resources/metrics?resource_id=missing")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_resource_alarms(client: AsyncClient) -> None:
    """Test GET /api/resources/{id}/alarms returns alarm list."""
    mock_alarms = [
        Alarm(
            alarm_name="HighCPU",
            alarm_arn="arn:aws:cloudwatch:us-east-1:123456789012:alarm:HighCPU",
            state="ALARM",
            severity="critical",
            resource_id="i-0abc123",
            region="us-east-1",
            account_id="123456789012",
        ),
    ]

    with patch(
        "src.api.resources._resource_service.get_resource_alarms",
        new_callable=AsyncMock,
        return_value=mock_alarms,
    ):
        response = await client.get("/api/resources/alarms?resource_id=i-0abc123")

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["alarm_name"] == "HighCPU"


@pytest.mark.asyncio
async def test_get_resource_security_groups(client: AsyncClient) -> None:
    """Test GET /api/resources/{id}/security-groups returns SG data."""
    mock_sg = SecurityGroupResponse(resource_id="i-0abc123", security_groups=[])

    with patch(
        "src.api.resources._resource_service.get_resource_security_groups",
        new_callable=AsyncMock,
        return_value=mock_sg,
    ):
        response = await client.get("/api/resources/security-groups?resource_id=i-0abc123")

    assert response.status_code == 200
    data = response.json()
    assert data["resource_id"] == "i-0abc123"


@pytest.mark.asyncio
async def test_get_resource_dependencies(client: AsyncClient) -> None:
    """Test GET /api/resources/{id}/dependencies returns graph."""
    mock_graph = DependencyGraph(
        root_id="i-0abc123",
        nodes=[
            GraphNode(
                id="i-0abc123",
                resource_type="AWS::EC2::Instance",
                name="test-instance",
            ),
        ],
        edges=[],
    )

    with patch(
        "src.api.resources._graph_service.build_subgraph",
        new_callable=AsyncMock,
        return_value=mock_graph,
    ):
        response = await client.get("/api/resources/dependencies?resource_id=i-0abc123")

    assert response.status_code == 200
    data = response.json()
    assert data["root_id"] == "i-0abc123"
    assert len(data["nodes"]) == 1
