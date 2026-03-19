"""Tests for blast radius API endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient

from src.models.blast_radius import BlastRadiusResult, ImpactSummary
from src.models.graph import GraphNode


@pytest.mark.asyncio
async def test_blast_radius_endpoint(client: AsyncClient) -> None:
    """Test GET /api/resources/{id}/blast-radius returns result."""
    mock_result = BlastRadiusResult(
        root_id="i-001",
        affected_resources=[
            GraphNode(id="i-001", resource_type="AWS::EC2::Instance", name="server-1"),
        ],
        edges=[],
        impact_summary=ImpactSummary(total_affected=0, services_affected=[], severity_score="low"),
    )
    with patch(
        "src.api.resources.analyze_blast_radius",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        response = await client.get("/api/resources/blast-radius?resource_id=i-001")

    assert response.status_code == 200
    data = response.json()
    assert data["root_id"] == "i-001"
    assert data["impact_summary"]["severity_score"] == "low"


@pytest.mark.asyncio
async def test_blast_radius_export(client: AsyncClient) -> None:
    """Test GET /api/resources/{id}/blast-radius/export returns markdown."""
    mock_result = BlastRadiusResult(
        root_id="i-001",
        affected_resources=[
            GraphNode(id="i-001", resource_type="AWS::EC2::Instance", name="server-1"),
        ],
        edges=[],
        impact_summary=ImpactSummary(total_affected=0, services_affected=[], severity_score="low"),
    )
    with patch(
        "src.api.resources.analyze_blast_radius",
        new_callable=AsyncMock,
        return_value=mock_result,
    ):
        response = await client.get("/api/resources/blast-radius/export?resource_id=i-001")

    assert response.status_code == 200
    data = response.json()
    assert "markdown" in data
    assert "Blast Radius Report" in data["markdown"]
