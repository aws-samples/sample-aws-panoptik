"""Network service: reads VPC topology from Redis cache, builds graph data."""

from __future__ import annotations

import logging
from typing import Any

from src.models.network import (
    InternetGatewaySummary,
    NatGatewaySummary,
    NetworkGraphEdge,
    NetworkGraphNode,
    NetworkTopology,
    NetworkTopologyGraph,
    RouteTableSummary,
    SecurityGroupSummary,
    SubnetSummary,
    VpcSummary,
)
from src.services.cache_service import cache_get_json, get_redis_client

logger = logging.getLogger(__name__)


class NetworkService:
    """Service layer for VPC network topology data."""

    async def get_vpcs(
        self,
        account_id: str | None = None,
        region: str | None = None,
    ) -> list[VpcSummary]:
        """Get all cached VPCs, optionally filtered by account/region."""
        vpcs: list[VpcSummary] = []

        client = await get_redis_client()
        if client is None:
            return vpcs

        pattern = "network:vpcs:*"
        cursor = 0
        while True:
            cursor, keys = await client.scan(cursor, match=pattern, count=100)
            for key in keys:
                parts = key.split(":")
                if len(parts) < 4:
                    continue
                key_account = parts[2]
                key_region = parts[3]

                if account_id and key_account != account_id:
                    continue
                if region and key_region != region:
                    continue

                data = await cache_get_json(key)
                if data and isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict):
                            vpcs.append(VpcSummary(**item))

            if cursor == 0:
                break

        return sorted(vpcs, key=lambda v: (v.region, v.vpc_id))

    async def _get_region_data(
        self,
        cache_prefix: str,
        vpc_id: str,
    ) -> list[dict[str, Any]]:
        """Scan Redis for cached network data and filter by vpc_id."""
        results: list[dict[str, Any]] = []

        client = await get_redis_client()
        if client is None:
            return results

        pattern = f"network:{cache_prefix}:*"
        cursor = 0
        while True:
            cursor, keys = await client.scan(cursor, match=pattern, count=100)
            for key in keys:
                data = await cache_get_json(key)
                if data and isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict) and item.get("vpc_id") == vpc_id:
                            results.append(item)
            if cursor == 0:
                break

        return results

    async def get_vpc_topology(self, vpc_id: str) -> NetworkTopology | None:
        """Assemble full network topology for a specific VPC."""
        # Find the VPC
        all_vpcs = await self.get_vpcs()
        vpc = next((v for v in all_vpcs if v.vpc_id == vpc_id), None)
        if vpc is None:
            return None

        subnets_raw = await self._get_region_data("subnets", vpc_id)
        igws_raw = await self._get_region_data("igws", vpc_id)
        natgws_raw = await self._get_region_data("natgws", vpc_id)
        rts_raw = await self._get_region_data("routetables", vpc_id)
        sgs_raw = await self._get_region_data("securitygroups", vpc_id)

        return NetworkTopology(
            vpc=vpc,
            subnets=[SubnetSummary(**s) for s in subnets_raw],
            internet_gateways=[InternetGatewaySummary(**i) for i in igws_raw],
            nat_gateways=[NatGatewaySummary(**n) for n in natgws_raw],
            route_tables=[RouteTableSummary(**rt) for rt in rts_raw],
            security_groups=[SecurityGroupSummary(**sg) for sg in sgs_raw],
        )

    async def build_topology_graph(self, vpc_id: str) -> NetworkTopologyGraph | None:
        """Build a Cytoscape-ready compound graph for a VPC."""
        topology = await self.get_vpc_topology(vpc_id)
        if topology is None:
            return None

        nodes: list[NetworkGraphNode] = []
        edges: list[NetworkGraphEdge] = []

        # VPC as root compound node
        vpc = topology.vpc
        nodes.append(NetworkGraphNode(
            id=vpc.vpc_id,
            label=vpc.name or vpc.vpc_id,
            resource_type="VPC",
            metadata={"cidr": vpc.cidr_block, "state": vpc.state},
        ))

        # Subnets as child compounds of VPC
        for subnet in topology.subnets:
            nodes.append(NetworkGraphNode(
                id=subnet.subnet_id,
                label=subnet.name or subnet.subnet_id,
                resource_type="Subnet",
                parent=vpc.vpc_id,
                metadata={
                    "cidr": subnet.cidr_block,
                    "az": subnet.availability_zone,
                    "public": str(subnet.map_public_ip),
                },
            ))

        # Internet Gateways
        for igw in topology.internet_gateways:
            nodes.append(NetworkGraphNode(
                id=igw.igw_id,
                label=igw.name or igw.igw_id,
                resource_type="InternetGateway",
                metadata={"state": igw.state},
            ))
            edges.append(NetworkGraphEdge(
                source=igw.igw_id,
                target=vpc.vpc_id,
                label="attached",
            ))

        # NAT Gateways (inside their subnet)
        for nat in topology.nat_gateways:
            nodes.append(NetworkGraphNode(
                id=nat.nat_gw_id,
                label=nat.name or nat.nat_gw_id,
                resource_type="NatGateway",
                parent=nat.subnet_id if nat.subnet_id else vpc.vpc_id,
                metadata={"state": nat.state, "type": nat.connectivity_type},
            ))

        # Route Tables
        for rt in topology.route_tables:
            nodes.append(NetworkGraphNode(
                id=rt.route_table_id,
                label=rt.name or rt.route_table_id,
                resource_type="RouteTable",
                parent=vpc.vpc_id,
                metadata={},
            ))
            # Association edges
            for assoc in rt.associations:
                if assoc.subnet_id:
                    edges.append(NetworkGraphEdge(
                        source=rt.route_table_id,
                        target=assoc.subnet_id,
                        label="associated",
                        style="dashed",
                    ))
                elif assoc.is_main:
                    edges.append(NetworkGraphEdge(
                        source=rt.route_table_id,
                        target=vpc.vpc_id,
                        label="main",
                        style="dashed",
                    ))
            # Route edges to gateways
            for route in rt.routes:
                if route.target and route.target != "local":
                    # Check if target is a known node
                    target_id = route.target
                    edges.append(NetworkGraphEdge(
                        source=rt.route_table_id,
                        target=target_id,
                        label=route.destination,
                    ))

        # Security Groups
        for sg in topology.security_groups:
            nodes.append(NetworkGraphNode(
                id=sg.group_id,
                label=sg.group_name or sg.group_id,
                resource_type="SecurityGroup",
                parent=vpc.vpc_id,
                metadata={"description": sg.description},
            ))

        return NetworkTopologyGraph(nodes=nodes, edges=edges)

    async def get_security_group_detail(
        self, sg_id: str
    ) -> SecurityGroupSummary | None:
        """Find a security group by ID across all cached data."""
        client = await get_redis_client()
        if client is None:
            return None

        cursor = 0
        while True:
            cursor, keys = await client.scan(
                cursor, match="network:securitygroups:*", count=100
            )
            for key in keys:
                data = await cache_get_json(key)
                if data and isinstance(data, list):
                    for item in data:
                        if isinstance(item, dict) and item.get("group_id") == sg_id:
                            return SecurityGroupSummary(**item)
            if cursor == 0:
                break

        return None
