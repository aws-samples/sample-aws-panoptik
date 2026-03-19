"""Resource service: read from Redis cache, filter, paginate, build region summaries."""

from __future__ import annotations

import logging
from typing import Any

from src.models.alarm import Alarm
from src.models.region import RegionSummary
from src.models.resource import Resource, ResourceListResponse, ResourceSummary
from src.models.security_group import (
    SecurityGroupInfo,
    SecurityGroupResponse,
)
from src.services.account_service import get_enabled_accounts
from src.services.cache_service import cache_get_json
from src.utils.region_metadata import REGION_METADATA

logger = logging.getLogger(__name__)


class ResourceService:
    """Service for reading resources from Redis cache."""

    async def get_regions(
        self, account_id: str | None = None
    ) -> list[RegionSummary]:
        """Get region summaries from cache across all accounts."""
        all_summaries: list[RegionSummary] = []
        seen_regions: set[str] = set()

        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        for account in accounts:
            cached = await cache_get_json(f"regions:{account.account_id}")
            if isinstance(cached, list):
                for item in cached:
                    if isinstance(item, dict):
                        region_code = item.get("region", "")
                        if region_code not in seen_regions:
                            all_summaries.append(RegionSummary.model_validate(item))
                            seen_regions.add(region_code)

        # Fill in any regions not yet in cache
        for region_code, meta in REGION_METADATA.items():
            if region_code not in seen_regions:
                all_summaries.append(RegionSummary(
                    region=region_code,
                    name=meta.name,
                    latitude=meta.latitude,
                    longitude=meta.longitude,
                ))

        return sorted(all_summaries, key=lambda r: r.region)

    async def get_region_resources(
        self,
        region: str,
        page: int = 1,
        page_size: int = 50,
        service: str | None = None,
        status: str | None = None,
        account_id: str | None = None,
    ) -> ResourceListResponse:
        """Get paginated resources for a specific region."""
        page_size = min(page_size, 200)
        page = max(page, 1)

        all_resources: list[dict[str, Any]] = []
        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]
        for account in accounts:
            cached = await cache_get_json(f"resources:{account.account_id}:{region}")
            if isinstance(cached, list):
                all_resources.extend(
                    item for item in cached if isinstance(item, dict)
                )

        # Enrich with alarm data from alarm cache
        alarm_map: dict[str, str] = {}
        for account in accounts:
            alarm_cache = await cache_get_json(f"alarms:{account.account_id}:{region}")
            if isinstance(alarm_cache, list):
                for alarm in alarm_cache:
                    if isinstance(alarm, dict) and alarm.get("state") == "ALARM":
                        rid = alarm.get("resource_id", "")
                        if rid:
                            name = alarm.get("alarm_name", "Unknown")
                            alarm_map[rid] = f"{name}: {alarm.get('state', '')}"

        # Apply alarm descriptions to resources
        for r in all_resources:
            rid = r.get("resource_id", "")
            if rid in alarm_map:
                r["alarm_description"] = alarm_map[rid]

        # Apply filters
        filtered = all_resources
        if service:
            filtered = [r for r in filtered if r.get("service") == service]
        if status:
            filtered = [r for r in filtered if r.get("status") == status]

        total = len(filtered)
        start = (page - 1) * page_size
        end = start + page_size
        page_items = filtered[start:end]

        items = [ResourceSummary.model_validate(r) for r in page_items]

        return ResourceListResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
        )

    async def get_resource_detail(self, resource_id: str) -> Resource | None:
        """Get full resource detail by ID."""
        for account in get_enabled_accounts():
            cached = await cache_get_json(
                f"resource:{account.account_id}:{resource_id}"
            )
            if isinstance(cached, dict):
                return Resource.model_validate(cached)
        return None

    async def get_resource_alarms(self, resource_id: str) -> list[Alarm]:
        """Get active alarms for a specific resource."""
        alarms: list[Alarm] = []

        for account in get_enabled_accounts():
            # Search alarms across all regions for this resource
            for region_code in REGION_METADATA:
                cached = await cache_get_json(f"alarms:{account.account_id}:{region_code}")
                if not isinstance(cached, list):
                    continue
                for item in cached:
                    if isinstance(item, dict) and item.get("resource_id") == resource_id:
                        alarms.append(Alarm.model_validate(item))

        return alarms

    async def get_resource_security_groups(
        self, resource_id: str
    ) -> SecurityGroupResponse:
        """Get security group info for a resource from cache."""
        cached = await cache_get_json(f"aws:security-groups:{resource_id}")
        if isinstance(cached, dict):
            return SecurityGroupResponse.model_validate(cached)

        # Try to extract SG IDs from resource configuration
        resource = await self.get_resource_detail(resource_id)
        if resource is None:
            return SecurityGroupResponse(resource_id=resource_id)

        sg_ids = self._extract_security_group_ids(resource)
        if not sg_ids:
            return SecurityGroupResponse(resource_id=resource_id)

        # Return placeholder with group IDs (actual SG rules fetched on-demand)
        groups = [
            SecurityGroupInfo(
                group_id=sg_id,
                group_name=sg_id,
                rules=[],
            )
            for sg_id in sg_ids
        ]

        return SecurityGroupResponse(
            resource_id=resource_id,
            security_groups=groups,
        )

    @staticmethod
    def _cfg(d: dict, *keys: str) -> Any:
        """Get nested config value, trying each key as-is then common case variants.

        AWS Config uses PascalCase for some resource types (e.g. OpenSearch,
        ECS) and camelCase for others (e.g. ALB, EC2).  This helper tries the
        given key first, then the opposite initial-case variant, and also a
        fully-uppercased-prefix variant for acronyms like vpc -> VPC.
        """
        current: Any = d
        for key in keys:
            if not isinstance(current, dict):
                return None
            if key in current:
                current = current[key]
            elif key[0].upper() + key[1:] in current:
                current = current[key[0].upper() + key[1:]]
            elif key[0].lower() + key[1:] in current:
                current = current[key[0].lower() + key[1:]]
            elif key.upper() in current:
                # Handles acronyms: e.g. "vpcOptions" not found, try "VPCOPTIONS"
                # — unlikely but safe fallback
                current = current[key.upper()]
            else:
                return None
        return current

    def _extract_security_group_ids(self, resource: Resource) -> list[str]:
        """Extract security group IDs from resource configuration."""
        config = resource.configuration
        if not isinstance(config, dict):
            return []

        sg_ids: list[str] = []
        rtype = resource.resource_type
        _cfg = self._cfg

        if rtype == "AWS::EC2::Instance":
            # configuration.securityGroups[*].groupId
            for sg in config.get("securityGroups", []) or []:
                if isinstance(sg, dict) and sg.get("groupId"):
                    sg_ids.append(str(sg["groupId"]))

        elif rtype == "AWS::OpenSearch::Domain":
            # AWS Config returns PascalCase: VPCOptions.SecurityGroupIds
            vpc = _cfg(config, "VPCOptions") or _cfg(config, "vpcOptions") or {}
            sg_list = _cfg(vpc, "SecurityGroupIds") or _cfg(vpc, "securityGroupIds") or []
            for gid in sg_list:
                if gid:
                    sg_ids.append(str(gid))

        elif rtype == "AWS::ECS::Service":
            # AWS Config returns PascalCase: NetworkConfiguration.AwsvpcConfiguration.SecurityGroups
            net = _cfg(config, "NetworkConfiguration") or _cfg(config, "networkConfiguration") or {}
            vpc_cfg = _cfg(net, "AwsvpcConfiguration") or _cfg(net, "awsvpcConfiguration") or {}
            sg_list = _cfg(vpc_cfg, "SecurityGroups") or _cfg(vpc_cfg, "securityGroups") or []
            for gid in sg_list:
                if gid:
                    sg_ids.append(str(gid))

        elif rtype in ("AWS::RDS::DBInstance", "AWS::RDS::DBCluster"):
            # configuration.vpcSecurityGroups[*].vpcSecurityGroupId
            sg_list = _cfg(config, "vpcSecurityGroups") or _cfg(config, "VpcSecurityGroups") or []
            for sg in sg_list:
                if isinstance(sg, dict):
                    gid = sg.get("vpcSecurityGroupId") or sg.get("VpcSecurityGroupId") or ""
                    if gid:
                        sg_ids.append(str(gid))

        elif rtype == "AWS::Lambda::Function":
            # configuration.vpcConfig.securityGroupIds
            vpc = _cfg(config, "vpcConfig") or _cfg(config, "VpcConfig") or {}
            sg_list = _cfg(vpc, "securityGroupIds") or _cfg(vpc, "SecurityGroupIds") or []
            for gid in sg_list:
                if gid:
                    sg_ids.append(str(gid))

        elif rtype in (
            "AWS::ElasticLoadBalancingV2::LoadBalancer",
            "AWS::ElasticLoadBalancing::LoadBalancer",
        ):
            # configuration.securityGroups — may be plain strings or {value: "sg-..."}
            for item in config.get("securityGroups", []) or []:
                if isinstance(item, dict):
                    gid = item.get("value", "")
                elif isinstance(item, str):
                    gid = item
                else:
                    gid = ""
                if gid:
                    sg_ids.append(str(gid))

        elif rtype == "AWS::Redshift::Cluster":
            # configuration.vpcSecurityGroups[*].vpcSecurityGroupId
            sg_list = _cfg(config, "vpcSecurityGroups") or _cfg(config, "VpcSecurityGroups") or []
            for sg in sg_list:
                if isinstance(sg, dict):
                    gid = sg.get("vpcSecurityGroupId") or sg.get("VpcSecurityGroupId") or ""
                    if gid:
                        sg_ids.append(str(gid))

        elif rtype in (
            "AWS::ElastiCache::CacheCluster",
            "AWS::ElastiCache::ReplicationGroup",
        ):
            # configuration.securityGroups[*].securityGroupId
            sg_list = _cfg(config, "securityGroups") or _cfg(config, "SecurityGroups") or []
            for sg in sg_list:
                if isinstance(sg, dict):
                    gid = sg.get("securityGroupId") or sg.get("SecurityGroupId") or ""
                    if gid:
                        sg_ids.append(str(gid))

        return list(dict.fromkeys(sg_ids))
