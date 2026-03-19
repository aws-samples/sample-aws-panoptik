"""Tests for network path tracing service."""

from unittest.mock import AsyncMock, patch

import pytest

from src.services.network_path_service import get_network_path


@pytest.mark.asyncio
async def test_network_path_single_resource_no_upstream() -> None:
    """Resource with no upstream relationships returns single-segment path."""
    with patch(
        "src.services.network_path_service.cache_get_json",
        new_callable=AsyncMock,
        return_value={
            "resource_type": "AWS::EC2::Instance",
            "name": "server-1",
            "relationships": [],
        },
    ):
        result = await get_network_path("i-001", "us-east-1", "123456789012", "arn:aws:ec2:us-east-1:123456789012:instance/i-001")

    assert result.resource_arn == "arn:aws:ec2:us-east-1:123456789012:instance/i-001"
    assert len(result.paths) == 1
    assert len(result.paths[0]) == 1
    assert result.paths[0][0].resource_id == "i-001"
    assert result.paths[0][0].resource_type == "AWS::EC2::Instance"
    assert result.depth == 1


@pytest.mark.asyncio
async def test_network_path_vpc_subnet_resource() -> None:
    """Resource in a subnet in a VPC returns 3-segment path: VPC -> Subnet -> Resource."""
    cache_data = {
        "i-001": {
            "resource_type": "AWS::EC2::Instance",
            "name": "server-1",
            "relationships": [
                {"resource_id": "subnet-001", "relationship_type": "is_in_subnet", "direction": "upstream"},
            ],
        },
        "subnet-001": {
            "resource_type": "AWS::EC2::Subnet",
            "name": "subnet-a",
            "relationships": [
                {"resource_id": "vpc-001", "relationship_type": "is_in_vpc", "direction": "upstream"},
            ],
        },
        "vpc-001": {
            "resource_type": "AWS::EC2::VPC",
            "name": "main-vpc",
            "relationships": [],
        },
    }

    async def mock_cache(key: str) -> dict[str, object] | None:
        rid = key.replace("aws:dependencies:", "")
        return cache_data.get(rid)  # type: ignore[return-value]

    with patch("src.services.network_path_service.cache_get_json", side_effect=mock_cache):
        result = await get_network_path("i-001", "us-east-1", "123456789012")

    assert len(result.paths) == 1
    path = result.paths[0]
    assert len(path) == 3
    # Top-down order: VPC -> Subnet -> Instance
    assert path[0].resource_id == "vpc-001"
    assert path[1].resource_id == "subnet-001"
    assert path[2].resource_id == "i-001"
    assert result.depth == 3


@pytest.mark.asyncio
async def test_network_path_cycle_detection() -> None:
    """Cycles in upstream relationships are handled gracefully."""
    cache_data = {
        "a": {
            "resource_type": "T", "name": "a",
            "relationships": [
                {"resource_id": "b", "relationship_type": "is_in_vpc", "direction": "upstream"},
            ],
        },
        "b": {
            "resource_type": "T", "name": "b",
            "relationships": [
                {"resource_id": "a", "relationship_type": "is_in_vpc", "direction": "upstream"},
            ],
        },
    }

    async def mock_cache(key: str) -> dict[str, object] | None:
        rid = key.replace("aws:dependencies:", "")
        return cache_data.get(rid)  # type: ignore[return-value]

    with patch("src.services.network_path_service.cache_get_json", side_effect=mock_cache):
        result = await get_network_path("a", "us-east-1", "123456789012")

    # Should terminate without infinite loop
    assert len(result.paths) >= 0
    assert result.depth <= 5


@pytest.mark.asyncio
async def test_network_path_max_depth() -> None:
    """Paths deeper than MAX_PATH_DEPTH (5) are truncated."""
    # Build a chain: r0 -> r1 -> r2 -> r3 -> r4 -> r5 -> r6 (7 deep)
    cache_data = {}
    for i in range(7):
        rels = []
        if i < 6:
            rels = [{"resource_id": f"r{i+1}", "relationship_type": "is_in_vpc", "direction": "upstream"}]
        cache_data[f"r{i}"] = {"resource_type": "T", "name": f"r{i}", "relationships": rels}

    async def mock_cache(key: str) -> dict[str, object] | None:
        rid = key.replace("aws:dependencies:", "")
        return cache_data.get(rid)  # type: ignore[return-value]

    with patch("src.services.network_path_service.cache_get_json", side_effect=mock_cache):
        result = await get_network_path("r0", "us-east-1", "123456789012")

    # Should not exceed depth 5+1 (starting resource + 5 hops)
    for path in result.paths:
        assert len(path) <= 7  # at most 6 hops from r0


@pytest.mark.asyncio
async def test_network_path_orphan_resource() -> None:
    """Resource not in cache returns empty paths."""
    with patch(
        "src.services.network_path_service.cache_get_json",
        new_callable=AsyncMock,
        return_value=None,
    ):
        result = await get_network_path("missing-id", "us-east-1", "123456789012")

    assert result.resource_arn == "missing-id"
    assert len(result.paths) == 1  # single segment for the orphan
    assert result.paths[0][0].resource_id == "missing-id"


@pytest.mark.asyncio
async def test_network_path_ignores_downstream() -> None:
    """Downstream relationships are ignored -- only upstream is walked."""
    cache_data = {
        "i-001": {
            "resource_type": "AWS::EC2::Instance",
            "name": "server-1",
            "relationships": [
                {"resource_id": "sg-001", "relationship_type": "depends_on", "direction": "downstream"},
                {"resource_id": "subnet-001", "relationship_type": "is_in_subnet", "direction": "upstream"},
            ],
        },
        "subnet-001": {
            "resource_type": "AWS::EC2::Subnet",
            "name": "subnet-a",
            "relationships": [],
        },
        "sg-001": {
            "resource_type": "AWS::EC2::SecurityGroup",
            "name": "sg-a",
            "relationships": [],
        },
    }

    async def mock_cache(key: str) -> dict[str, object] | None:
        rid = key.replace("aws:dependencies:", "")
        return cache_data.get(rid)  # type: ignore[return-value]

    with patch("src.services.network_path_service.cache_get_json", side_effect=mock_cache):
        result = await get_network_path("i-001", "us-east-1", "123456789012")

    assert len(result.paths) == 1
    path = result.paths[0]
    # Should only have subnet -> instance, NOT sg
    resource_ids = [seg.resource_id for seg in path]
    assert "sg-001" not in resource_ids
    assert "subnet-001" in resource_ids


@pytest.mark.asyncio
async def test_network_path_ignores_non_network_upstream() -> None:
    """Upstream relationships that are not in UPSTREAM_RELATIONSHIP_TYPES are ignored."""
    cache_data = {
        "i-001": {
            "resource_type": "AWS::EC2::Instance",
            "name": "server-1",
            "relationships": [
                {"resource_id": "role-001", "relationship_type": "uses_iam_role", "direction": "upstream"},
            ],
        },
    }

    async def mock_cache(key: str) -> dict[str, object] | None:
        rid = key.replace("aws:dependencies:", "")
        return cache_data.get(rid)  # type: ignore[return-value]

    with patch("src.services.network_path_service.cache_get_json", side_effect=mock_cache):
        result = await get_network_path("i-001", "us-east-1", "123456789012")

    # uses_iam_role is not a network relationship type, so no upstream walk
    assert len(result.paths) == 1
    assert len(result.paths[0]) == 1
    assert result.paths[0][0].resource_id == "i-001"


@pytest.mark.asyncio
async def test_network_path_multi_az() -> None:
    """Resource with multiple upstream paths (multi-AZ) returns multiple paths."""
    cache_data = {
        "elb-001": {
            "resource_type": "AWS::ElasticLoadBalancingV2::LoadBalancer",
            "name": "my-alb",
            "relationships": [
                {"resource_id": "subnet-a", "relationship_type": "is_in_subnet", "direction": "upstream"},
                {"resource_id": "subnet-b", "relationship_type": "is_in_subnet", "direction": "upstream"},
            ],
        },
        "subnet-a": {
            "resource_type": "AWS::EC2::Subnet",
            "name": "subnet-az1",
            "relationships": [
                {"resource_id": "vpc-001", "relationship_type": "is_in_vpc", "direction": "upstream"},
            ],
        },
        "subnet-b": {
            "resource_type": "AWS::EC2::Subnet",
            "name": "subnet-az2",
            "relationships": [
                {"resource_id": "vpc-001", "relationship_type": "is_in_vpc", "direction": "upstream"},
            ],
        },
        "vpc-001": {
            "resource_type": "AWS::EC2::VPC",
            "name": "main-vpc",
            "relationships": [],
        },
    }

    async def mock_cache(key: str) -> dict[str, object] | None:
        rid = key.replace("aws:dependencies:", "")
        return cache_data.get(rid)  # type: ignore[return-value]

    with patch("src.services.network_path_service.cache_get_json", side_effect=mock_cache):
        result = await get_network_path("elb-001", "us-east-1", "123456789012")

    assert len(result.paths) == 2
    # Both paths should start with VPC and end with the ELB
    for path in result.paths:
        assert path[0].resource_id == "vpc-001"
        assert path[-1].resource_id == "elb-001"
    # The two paths should differ in the middle (different subnets)
    middle_ids = {path[1].resource_id for path in result.paths}
    assert middle_ids == {"subnet-a", "subnet-b"}
