"""Tests for blast radius service."""

from unittest.mock import AsyncMock, patch

import pytest

from src.models.graph import GraphNode
from src.services.blast_radius_service import (
    _compute_impact,
    analyze_blast_radius,
    export_blast_radius_markdown,
)


@pytest.mark.asyncio
async def test_blast_radius_single_node() -> None:
    """Test blast radius with a single node (no downstream)."""
    with patch(
        "src.services.blast_radius_service.cache_get_json",
        new_callable=AsyncMock,
        return_value={
            "resource_type": "AWS::EC2::Instance",
            "name": "server-1",
            "region": "us-east-1",
            "health_status": "healthy",
            "service": "EC2",
            "relationships": [],
        },
    ):
        result = await analyze_blast_radius("i-001")

    assert result.root_id == "i-001"
    assert result.impact_summary.total_affected == 0
    assert result.impact_summary.severity_score == "low"


@pytest.mark.asyncio
async def test_blast_radius_with_downstream() -> None:
    """Test blast radius with downstream resources."""
    cache_data = {
        "i-001": {
            "resource_type": "AWS::EC2::Instance",
            "name": "server-1",
            "region": "us-east-1",
            "health_status": "healthy",
            "service": "EC2",
            "relationships": [
                {"resource_id": "sg-001", "relationship_type": "depends_on", "direction": "downstream"},
            ],
        },
        "sg-001": {
            "resource_type": "AWS::EC2::SecurityGroup",
            "name": "web-sg",
            "region": "us-east-1",
            "health_status": "unknown",
            "service": "EC2",
            "relationships": [],
        },
    }

    async def mock_cache(key: str) -> dict[str, object] | None:
        rid = key.replace("aws:dependencies:", "")
        return cache_data.get(rid)  # type: ignore[return-value]

    with patch(
        "src.services.blast_radius_service.cache_get_json",
        side_effect=mock_cache,
    ):
        result = await analyze_blast_radius("i-001")

    assert result.root_id == "i-001"
    assert len(result.affected_resources) == 2
    assert result.impact_summary.total_affected == 1


@pytest.mark.asyncio
async def test_blast_radius_cycle_detection() -> None:
    """Test that blast radius handles cycles correctly."""
    cache_data = {
        "a": {
            "resource_type": "T", "name": "a", "region": "us-east-1",
            "health_status": "unknown", "service": "Svc",
            "relationships": [{"resource_id": "b", "relationship_type": "to", "direction": "downstream"}],
        },
        "b": {
            "resource_type": "T", "name": "b", "region": "us-east-1",
            "health_status": "unknown", "service": "Svc",
            "relationships": [{"resource_id": "a", "relationship_type": "to", "direction": "downstream"}],
        },
    }

    async def mock_cache(key: str) -> dict[str, object] | None:
        rid = key.replace("aws:dependencies:", "")
        return cache_data.get(rid)  # type: ignore[return-value]

    with patch(
        "src.services.blast_radius_service.cache_get_json",
        side_effect=mock_cache,
    ):
        result = await analyze_blast_radius("a")

    node_ids = {n.id for n in result.affected_resources}
    assert "a" in node_ids
    assert "b" in node_ids
    assert len(result.affected_resources) == 2


@pytest.mark.asyncio
async def test_blast_radius_skips_upstream() -> None:
    """Test that blast radius ignores upstream relationships."""
    cache_data = {
        "a": {
            "resource_type": "T", "name": "a", "region": "us-east-1",
            "health_status": "unknown", "service": "Svc",
            "relationships": [
                {"resource_id": "b", "relationship_type": "to", "direction": "upstream"},
            ],
        },
    }

    async def mock_cache(key: str) -> dict[str, object] | None:
        rid = key.replace("aws:dependencies:", "")
        return cache_data.get(rid)  # type: ignore[return-value]

    with patch(
        "src.services.blast_radius_service.cache_get_json",
        side_effect=mock_cache,
    ):
        result = await analyze_blast_radius("a")

    assert len(result.affected_resources) == 1
    assert result.affected_resources[0].id == "a"


def test_compute_impact_low() -> None:
    """Test low severity scoring."""
    affected = [GraphNode(id=f"n{i}", resource_type="AWS::EC2::Instance", name=f"n{i}") for i in range(3)]
    impact = _compute_impact(affected)
    assert impact.severity_score == "low"
    assert impact.total_affected == 3


def test_compute_impact_critical_by_count() -> None:
    """Test critical severity by count (>20)."""
    affected = [GraphNode(id=f"n{i}", resource_type="AWS::EC2::Instance", name=f"n{i}") for i in range(25)]
    impact = _compute_impact(affected)
    assert impact.severity_score == "critical"


def test_compute_impact_critical_by_type() -> None:
    """Test critical severity by resource type (RDS)."""
    affected = [
        GraphNode(id="rds-1", resource_type="AWS::RDS::DBInstance", name="db", service="RDS"),
    ]
    impact = _compute_impact(affected)
    assert impact.severity_score == "critical"


def test_compute_impact_medium() -> None:
    """Test medium severity scoring."""
    affected = [GraphNode(id=f"n{i}", resource_type="AWS::EC2::Instance", name=f"n{i}") for i in range(7)]
    impact = _compute_impact(affected)
    assert impact.severity_score == "medium"


def test_compute_impact_high() -> None:
    """Test high severity scoring."""
    affected = [GraphNode(id=f"n{i}", resource_type="AWS::EC2::Instance", name=f"n{i}") for i in range(15)]
    impact = _compute_impact(affected)
    assert impact.severity_score == "high"


def test_export_markdown() -> None:
    """Test markdown export."""
    from src.models.blast_radius import BlastRadiusResult, ImpactSummary

    result = BlastRadiusResult(
        root_id="i-001",
        affected_resources=[
            GraphNode(id="i-001", resource_type="AWS::EC2::Instance", name="server-1",
                      region="us-east-1", service="EC2", health_status="healthy"),
        ],
        edges=[],
        impact_summary=ImpactSummary(total_affected=1, services_affected=["EC2"], severity_score="low"),
    )
    md = export_blast_radius_markdown(result)
    assert "# Blast Radius Report: i-001" in md
    assert "| i-001 |" in md
