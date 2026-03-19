"""Blast radius service: recursive downstream traversal with impact scoring."""

from __future__ import annotations

import logging

from src.models.blast_radius import BlastRadiusResult, ImpactSummary
from src.models.graph import GraphEdge, GraphNode
from src.services.cache_service import cache_get_json

logger = logging.getLogger(__name__)

# R4: max 10 depth with cycle detection (not "unlimited depth")
MAX_BLAST_RADIUS_DEPTH = 10

# Resource types considered critical for severity scoring
CRITICAL_RESOURCE_TYPES = {"AWS::RDS::DBInstance", "AWS::RDS::DBCluster",
                           "AWS::ElasticLoadBalancingV2::LoadBalancer",
                           "AWS::ElasticLoadBalancing::LoadBalancer"}


async def analyze_blast_radius(resource_id: str) -> BlastRadiusResult:
    """Traverse downstream dependencies and compute impact."""
    visited_nodes: dict[str, GraphNode] = {}
    edges: list[GraphEdge] = []
    visited_edges: set[tuple[str, str, str]] = set()

    await _traverse_downstream(
        resource_id, 0, visited_nodes, edges, visited_edges
    )

    affected = [n for nid, n in visited_nodes.items() if nid != resource_id]
    impact = _compute_impact(affected)

    all_nodes = sorted(
        visited_nodes.values(),
        key=lambda n: n.criticality_score,
        reverse=True,
    )

    return BlastRadiusResult(
        root_id=resource_id,
        affected_resources=all_nodes,
        edges=edges,
        impact_summary=impact,
    )


async def _traverse_downstream(
    resource_id: str,
    depth: int,
    visited_nodes: dict[str, GraphNode],
    edges: list[GraphEdge],
    visited_edges: set[tuple[str, str, str]],
) -> None:
    """Recursively traverse downstream dependencies only."""
    if depth > MAX_BLAST_RADIUS_DEPTH:
        return
    if resource_id in visited_nodes:
        return  # cycle detection

    cached = await cache_get_json(f"aws:dependencies:{resource_id}")
    if not isinstance(cached, dict):
        visited_nodes[resource_id] = GraphNode(
            id=resource_id,
            resource_type="unknown",
            name=resource_id,
        )
        return

    visited_nodes[resource_id] = GraphNode(
        id=resource_id,
        resource_type=str(cached.get("resource_type", "unknown")),
        name=str(cached.get("name", resource_id)),
        region=str(cached.get("region", "")),
        health_status=str(cached.get("health_status", "unknown")),
        service=str(cached.get("service", "")),
        criticality_score=int(cached.get("criticality_score", 0)),
        severity_level=str(cached.get("severity_level", "low")),
    )

    relationships = cached.get("relationships", [])
    if not isinstance(relationships, list):
        return

    for rel in relationships:
        if not isinstance(rel, dict):
            continue
        target_id = str(rel.get("resource_id", ""))
        rel_type = str(rel.get("relationship_type", "related_to"))
        direction = str(rel.get("direction", "downstream"))
        if not target_id:
            continue
        # Only follow downstream relationships
        if direction == "upstream":
            continue

        edge_key = (resource_id, target_id, rel_type)
        if edge_key not in visited_edges:
            visited_edges.add(edge_key)
            edges.append(
                GraphEdge(
                    source=resource_id,
                    target=target_id,
                    relationship_type=rel_type,
                )
            )

        await _traverse_downstream(
            target_id, depth + 1, visited_nodes, edges, visited_edges
        )


def _compute_impact(affected: list[GraphNode]) -> ImpactSummary:
    """Compute impact summary from affected resources."""
    total = len(affected)
    services = sorted({n.service for n in affected if n.service})
    resource_types = {n.resource_type for n in affected}

    has_critical = bool(resource_types & CRITICAL_RESOURCE_TYPES)

    if total > 20 or has_critical:
        severity = "critical"
    elif total > 10:
        severity = "high"
    elif total > 5:
        severity = "medium"
    else:
        severity = "low"

    by_criticality = {"critical": 0, "high": 0, "medium": 0, "low": 0}
    for node in affected:
        level = node.severity_level if node.severity_level in by_criticality else "low"
        by_criticality[level] += 1

    return ImpactSummary(
        total_affected=total,
        services_affected=services,
        severity_score=severity,
        by_criticality=by_criticality,
    )


def export_blast_radius_markdown(result: BlastRadiusResult) -> str:
    """Export blast radius analysis as Markdown."""
    lines = [
        f"# Blast Radius Report: {result.root_id}",
        "",
        "## Impact Summary",
        f"- **Total Affected:** {result.impact_summary.total_affected}",
        f"- **Severity:** {result.impact_summary.severity_score.upper()}",
        f"- **Services:** {', '.join(result.impact_summary.services_affected) or 'None'}",
        "",
        "## Affected Resources",
        "",
        "| ID | Type | Service | Region | Health |",
        "|---|---|---|---|---|",
    ]

    for node in result.affected_resources:
        lines.append(
            f"| {node.id} | {node.resource_type} | {node.service} "
            f"| {node.region} | {node.health_status} |"
        )

    return "\n".join(lines) + "\n"
