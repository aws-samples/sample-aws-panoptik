"""Graph service: build dependency subgraphs from cached Config relationships."""

from __future__ import annotations

import logging

from src.models.graph import DependencyGraph, GraphEdge, GraphNode
from src.services.cache_service import cache_get_json

logger = logging.getLogger(__name__)

MAX_DEPTH = 3


class GraphService:
    """Service for building dependency subgraphs."""

    async def build_subgraph(self, resource_id: str, max_depth: int = MAX_DEPTH) -> DependencyGraph:
        """Build upstream + downstream dependency graph for a resource.

        Traverses cached relationship data up to max_depth hops.
        """
        visited_nodes: dict[str, GraphNode] = {}
        edges: list[GraphEdge] = []
        visited_edges: set[tuple[str, str, str]] = set()

        await self._traverse(resource_id, 0, max_depth, visited_nodes, edges, visited_edges)

        return DependencyGraph(
            root_id=resource_id,
            nodes=list(visited_nodes.values()),
            edges=edges,
        )

    async def _traverse(
        self,
        resource_id: str,
        depth: int,
        max_depth: int,
        visited_nodes: dict[str, GraphNode],
        edges: list[GraphEdge],
        visited_edges: set[tuple[str, str, str]],
    ) -> None:
        """Recursively traverse dependencies."""
        if depth > max_depth:
            return
        if resource_id in visited_nodes:
            return

        # Get cached dependency data
        cached = await cache_get_json(f"aws:dependencies:{resource_id}")
        if not isinstance(cached, dict):
            # Add a stub node if we know the ID but have no data
            visited_nodes[resource_id] = GraphNode(
                id=resource_id,
                resource_type="unknown",
                name=resource_id,
            )
            return

        # Add this node
        visited_nodes[resource_id] = GraphNode(
            id=resource_id,
            resource_type=str(cached.get("resource_type", "unknown")),
            name=str(cached.get("name", resource_id)),
            region=str(cached.get("region", "")),
            health_status=str(cached.get("health_status", "unknown")),
            service=str(cached.get("service", "")),
        )

        # Traverse relationships
        relationships = cached.get("relationships", [])
        if not isinstance(relationships, list):
            return

        for rel in relationships:
            if not isinstance(rel, dict):
                continue
            target_id = str(rel.get("resource_id", ""))
            rel_type = str(rel.get("relationship_type", "related_to"))
            if not target_id:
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

            await self._traverse(
                target_id, depth + 1, max_depth, visited_nodes, edges, visited_edges
            )
