"""Network topology collector: VPCs, subnets, gateways, route tables, security groups."""

from __future__ import annotations

import logging
from typing import Any

from src.collectors.base_collector import BaseCollector
from src.config import settings
from src.models.network import (
    InternetGatewaySummary,
    NatGatewaySummary,
    RouteEntry,
    RouteTableAssociation,
    RouteTableSummary,
    SecurityGroupRule,
    SecurityGroupSummary,
    SubnetSummary,
    VpcSummary,
)
from src.services.cache_service import cache_set_json

logger = logging.getLogger(__name__)

NETWORK_CACHE_TTL = settings.network_collection_interval * 60 + 300  # +5min buffer


def _get_name_tag(tags: list[dict[str, str]] | None) -> str:
    """Extract the Name tag from a list of AWS tags."""
    if not tags:
        return ""
    for tag in tags:
        if tag.get("Key") == "Name":
            return tag.get("Value", "")
    return ""


def _parse_sg_rules(raw_rules: list[dict[str, Any]]) -> list[SecurityGroupRule]:
    """Parse security group permission entries into SecurityGroupRule models."""
    rules: list[SecurityGroupRule] = []
    for r in raw_rules:
        cidrs = [ip.get("CidrIp", "") for ip in r.get("IpRanges", []) if ip.get("CidrIp")]
        cidrs.extend(ip.get("CidrIpv6", "") for ip in r.get("Ipv6Ranges", []) if ip.get("CidrIpv6"))
        sg_refs = [
            sg.get("GroupId", "") for sg in r.get("UserIdGroupPairs", []) if sg.get("GroupId")
        ]
        prefix_ids = [
            p.get("PrefixListId", "")
            for p in r.get("PrefixListIds", [])
            if p.get("PrefixListId")
        ]
        desc = ""
        if r.get("IpRanges"):
            desc = r["IpRanges"][0].get("Description", "")

        rules.append(SecurityGroupRule(
            protocol=r.get("IpProtocol", ""),
            from_port=r.get("FromPort", -1),
            to_port=r.get("ToPort", -1),
            cidr_ranges=cidrs,
            prefix_list_ids=prefix_ids,
            security_groups=sg_refs,
            description=desc,
        ))
    return rules


class NetworkCollector(BaseCollector):
    """Collect VPC networking resources across all accounts and regions."""

    async def run(self) -> None:
        """Iterate accounts and regions, collecting network topology data."""
        accounts = self.get_accounts()
        for account in accounts:
            account_id = account["account_id"]
            role_arn = account["role_arn"]
            external_id = account["external_id"]

            logger.info("Starting network topology collection for account %s", account_id)
            await self.collect_all_regions(
                service="ec2",
                account_id=account_id,
                role_arn=role_arn,
                external_id=external_id,
                collect_fn=self._collect_region,
            )

    async def _collect_region(
        self, client: Any, region: str, account_id: str
    ) -> None:
        """Collect all VPC networking resources in a single region."""
        # Collect VPCs
        vpcs = await self._collect_vpcs(client, region, account_id)
        await cache_set_json(
            f"network:vpcs:{account_id}:{region}",
            [v.model_dump() for v in vpcs],
            ttl=NETWORK_CACHE_TTL,
        )

        if not vpcs:
            return

        # Collect subnets
        subnets = await self._collect_subnets(client, region, account_id)
        await cache_set_json(
            f"network:subnets:{account_id}:{region}",
            [s.model_dump() for s in subnets],
            ttl=NETWORK_CACHE_TTL,
        )

        # Update VPC subnet counts
        subnet_counts: dict[str, int] = {}
        for s in subnets:
            subnet_counts[s.vpc_id] = subnet_counts.get(s.vpc_id, 0) + 1
        for v in vpcs:
            v.subnet_count = subnet_counts.get(v.vpc_id, 0)
        # Re-cache with updated counts
        await cache_set_json(
            f"network:vpcs:{account_id}:{region}",
            [v.model_dump() for v in vpcs],
            ttl=NETWORK_CACHE_TTL,
        )

        # Collect IGWs
        igws = await self._collect_internet_gateways(client, region)
        await cache_set_json(
            f"network:igws:{account_id}:{region}",
            [i.model_dump() for i in igws],
            ttl=NETWORK_CACHE_TTL,
        )

        # Collect NAT GWs
        nat_gws = await self._collect_nat_gateways(client, region)
        await cache_set_json(
            f"network:natgws:{account_id}:{region}",
            [n.model_dump() for n in nat_gws],
            ttl=NETWORK_CACHE_TTL,
        )

        # Collect route tables
        route_tables = await self._collect_route_tables(client, region)
        await cache_set_json(
            f"network:routetables:{account_id}:{region}",
            [rt.model_dump() for rt in route_tables],
            ttl=NETWORK_CACHE_TTL,
        )

        # Collect security groups
        sgs = await self._collect_security_groups(client, region)
        await cache_set_json(
            f"network:securitygroups:{account_id}:{region}",
            [sg.model_dump() for sg in sgs],
            ttl=NETWORK_CACHE_TTL,
        )

        logger.info(
            "Network collection for %s/%s: %d VPCs, %d subnets, %d IGWs, "
            "%d NAT GWs, %d route tables, %d SGs",
            account_id, region, len(vpcs), len(subnets), len(igws),
            len(nat_gws), len(route_tables), len(sgs),
        )

    async def _collect_vpcs(
        self, client: Any, region: str, account_id: str
    ) -> list[VpcSummary]:
        raw_vpcs = await self.paginate_sync_call(
            client, "describe_vpcs", result_key="Vpcs",
        )
        vpcs: list[VpcSummary] = []
        for raw in raw_vpcs:
            vpcs.append(VpcSummary(
                vpc_id=raw.get("VpcId", ""),
                cidr_block=raw.get("CidrBlock", ""),
                state=raw.get("State", ""),
                region=region,
                account_id=account_id,
                is_default=raw.get("IsDefault", False),
                name=_get_name_tag(raw.get("Tags")),
            ))
        return vpcs

    async def _collect_subnets(
        self, client: Any, region: str, account_id: str
    ) -> list[SubnetSummary]:
        raw = await self.paginate_sync_call(
            client, "describe_subnets", result_key="Subnets",
        )
        subnets: list[SubnetSummary] = []
        for s in raw:
            subnets.append(SubnetSummary(
                subnet_id=s.get("SubnetId", ""),
                vpc_id=s.get("VpcId", ""),
                cidr_block=s.get("CidrBlock", ""),
                availability_zone=s.get("AvailabilityZone", ""),
                state=s.get("State", ""),
                map_public_ip=s.get("MapPublicIpOnLaunch", False),
                available_ips=s.get("AvailableIpAddressCount", 0),
                name=_get_name_tag(s.get("Tags")),
            ))
        return subnets

    async def _collect_internet_gateways(
        self, client: Any, region: str
    ) -> list[InternetGatewaySummary]:
        raw = await self.paginate_sync_call(
            client, "describe_internet_gateways", result_key="InternetGateways",
        )
        igws: list[InternetGatewaySummary] = []
        for igw in raw:
            attachments = igw.get("Attachments", [])
            vpc_id = attachments[0].get("VpcId", "") if attachments else ""
            state = attachments[0].get("State", "") if attachments else "detached"
            igws.append(InternetGatewaySummary(
                igw_id=igw.get("InternetGatewayId", ""),
                vpc_id=vpc_id,
                state=state,
                name=_get_name_tag(igw.get("Tags")),
            ))
        return igws

    async def _collect_nat_gateways(
        self, client: Any, region: str
    ) -> list[NatGatewaySummary]:
        raw = await self.paginate_sync_call(
            client, "describe_nat_gateways", result_key="NatGateways",
        )
        nat_gws: list[NatGatewaySummary] = []
        for ng in raw:
            nat_gws.append(NatGatewaySummary(
                nat_gw_id=ng.get("NatGatewayId", ""),
                vpc_id=ng.get("VpcId", ""),
                subnet_id=ng.get("SubnetId", ""),
                state=ng.get("State", ""),
                connectivity_type=ng.get("ConnectivityType", ""),
                name=_get_name_tag(ng.get("Tags")),
            ))
        return nat_gws

    async def _collect_route_tables(
        self, client: Any, region: str
    ) -> list[RouteTableSummary]:
        raw = await self.paginate_sync_call(
            client, "describe_route_tables", result_key="RouteTables",
        )
        rts: list[RouteTableSummary] = []
        for rt in raw:
            associations = [
                RouteTableAssociation(
                    association_id=a.get("RouteTableAssociationId", ""),
                    subnet_id=a.get("SubnetId", ""),
                    is_main=a.get("Main", False),
                )
                for a in rt.get("Associations", [])
            ]
            routes = [
                RouteEntry(
                    destination=r.get(
                        "DestinationCidrBlock",
                        r.get("DestinationIpv6CidrBlock", ""),
                    ),
                    target=(
                        r.get("GatewayId", "")
                        or r.get("NatGatewayId", "")
                        or r.get("NetworkInterfaceId", "")
                        or r.get("TransitGatewayId", "")
                        or r.get("VpcPeeringConnectionId", "")
                        or "local"
                    ),
                    state=r.get("State", ""),
                )
                for r in rt.get("Routes", [])
            ]
            rts.append(RouteTableSummary(
                route_table_id=rt.get("RouteTableId", ""),
                vpc_id=rt.get("VpcId", ""),
                associations=associations,
                routes=routes,
                name=_get_name_tag(rt.get("Tags")),
            ))
        return rts

    async def _collect_security_groups(
        self, client: Any, region: str
    ) -> list[SecurityGroupSummary]:
        raw = await self.paginate_sync_call(
            client, "describe_security_groups", result_key="SecurityGroups",
        )
        sgs: list[SecurityGroupSummary] = []
        for sg in raw:
            sgs.append(SecurityGroupSummary(
                group_id=sg.get("GroupId", ""),
                group_name=sg.get("GroupName", ""),
                vpc_id=sg.get("VpcId", ""),
                description=sg.get("Description", ""),
                inbound_rules=_parse_sg_rules(sg.get("IpPermissions", [])),
                outbound_rules=_parse_sg_rules(sg.get("IpPermissionsEgress", [])),
            ))
        return sgs
