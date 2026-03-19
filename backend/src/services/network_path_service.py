"""Network path tracing: walk upstream relationships to build VPC->Subnet->SG->Resource paths."""

from __future__ import annotations

import logging

from src.models.network_path import NetworkPathResponse, PathSegment
from src.services.cache_service import cache_get_json

logger = logging.getLogger(__name__)

MAX_PATH_DEPTH = 5

UPSTREAM_RELATIONSHIP_TYPES = {
    "is_in_vpc",
    "is_in_subnet",
    "uses_security_group",
    "is_attached_to",
    "is_in_availability_zone",
}


async def get_network_path(
    resource_id: str, region: str, account_id: str, resource_arn: str = "",
) -> NetworkPathResponse:
    """Trace network hierarchy paths for a resource by walking upstream relationships."""
    paths: list[list[PathSegment]] = []
    visited: set[str] = set()

    await _walk_upstream(resource_id, [], paths, visited, 0)

    # Reverse each path so it reads top-down: VPC -> Subnet -> SG -> Resource
    reversed_paths = [list(reversed(p)) for p in paths]

    max_depth = max((len(p) for p in reversed_paths), default=0)

    return NetworkPathResponse(
        resource_arn=resource_arn or resource_id,
        paths=reversed_paths,
        depth=max_depth,
    )


async def _walk_upstream(
    resource_id: str,
    current_path: list[PathSegment],
    all_paths: list[list[PathSegment]],
    visited: set[str],
    depth: int,
) -> None:
    """Recursively walk upstream relationships to build network paths."""
    if depth > MAX_PATH_DEPTH:
        return
    if resource_id in visited:
        return  # cycle detection

    visited.add(resource_id)

    cached = await cache_get_json(f"aws:dependencies:{resource_id}")
    if not isinstance(cached, dict):
        # Orphan or missing resource -- record segment and end path
        segment = PathSegment(resource_id=resource_id)
        path_with_self = [*current_path, segment]
        if path_with_self:
            all_paths.append(path_with_self)
        visited.discard(resource_id)
        return

    resource_type = str(cached.get("resource_type", ""))

    relationships = cached.get("relationships", [])
    if not isinstance(relationships, list):
        relationships = []

    # Find upstream relationships (network hierarchy parents)
    upstream_rels = []
    for rel in relationships:
        if not isinstance(rel, dict):
            continue
        direction = str(rel.get("direction", ""))
        rel_type = str(rel.get("relationship_type", ""))
        target_id = str(rel.get("resource_id", ""))
        if not target_id:
            continue
        if direction == "upstream" and rel_type in UPSTREAM_RELATIONSHIP_TYPES:
            upstream_rels.append((target_id, rel_type))

    segment = PathSegment(
        resource_id=resource_id,
        resource_type=resource_type,
        relationship_type=current_path[-1].relationship_type if current_path else "",
    )
    path_with_self = [*current_path, segment]

    if not upstream_rels:
        # Reached the top of the hierarchy -- record complete path
        all_paths.append(path_with_self)
    else:
        for target_id, rel_type in upstream_rels:
            upstream_segment = PathSegment(
                resource_id=resource_id,
                resource_type=resource_type,
                relationship_type=rel_type,
            )
            await _walk_upstream(
                target_id,
                [*current_path, upstream_segment],
                all_paths,
                visited,
                depth + 1,
            )

    visited.discard(resource_id)  # allow different paths through same node
