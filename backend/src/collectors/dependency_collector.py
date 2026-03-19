"""Dependency collector: AWS Config relationships background worker."""

from __future__ import annotations

import asyncio
import json
import logging
from typing import Any

from src.collectors.base_collector import BaseCollector
from src.services.cache_service import cache_get_json, cache_set_json

logger = logging.getLogger(__name__)

DEPENDENCY_CACHE_TTL = 900  # 15 minutes

_TYPE_WEIGHTS: dict[str, int] = {
    "AWS::EC2::VPC": 25,
    "AWS::EC2::SecurityGroup": 20,
    "AWS::ElasticLoadBalancingV2::LoadBalancer": 20,
    "AWS::ECS::Service": 15,
    "AWS::RDS::DBInstance": 15,
    "AWS::Lambda::Function": 10,
    "AWS::EC2::Subnet": 10,
}
_DEFAULT_TYPE_WEIGHT = 5


class DependencyCollector(BaseCollector):
    """Collect resource relationships from AWS Config and store in Redis."""

    async def run(self) -> None:
        """Run dependency collection across all accounts."""
        accounts = self.get_accounts()
        if not accounts:
            logger.warning("No enabled accounts for dependency collection")
            return

        for account in accounts:
            account_id = account["account_id"]
            role_arn = account["role_arn"]
            external_id = account["external_id"]

            logger.info("Starting dependency collection for account %s", account_id)
            try:
                await self._collect_for_account(account_id, role_arn, external_id)
            except Exception:
                logger.error(
                    "Dependency collection failed for account %s",
                    account_id,
                    exc_info=True,
                )

    async def _collect_for_account(
        self, account_id: str, role_arn: str, external_id: str
    ) -> None:
        """Collect dependency data for all resources in an account."""
        regions = self.get_regions()
        total = 0

        for region in regions:
            try:
                client = await self.get_client_for_region(
                    "config", account_id, region, role_arn, external_id
                )
                if client is None:
                    continue

                count = await self._collect_region_dependencies(
                    client, region, account_id
                )
                total += count
            except Exception:
                logger.error(
                    "Dependency collection failed for %s in %s",
                    account_id, region, exc_info=True,
                )

        logger.info(
            "Dependency collection complete for account %s: %d resources",
            account_id, total,
        )

    async def _collect_region_dependencies(
        self, client: Any, region: str, account_id: str
    ) -> int:
        """Collect relationships for all cached resources in a region."""
        cached_resources = await cache_get_json(f"resources:{account_id}:{region}")
        if not isinstance(cached_resources, list):
            return 0

        count = 0
        # Process resources in batches using BatchGetResourceConfig (N2: uses paginator)
        resource_keys: list[dict[str, str]] = []
        resource_map: dict[str, dict[str, Any]] = {}

        for res in cached_resources:
            if not isinstance(res, dict):
                continue
            rid = str(res.get("resource_id", ""))
            rtype = str(res.get("resource_type", ""))
            if rid and rtype:
                resource_keys.append({
                    "resourceType": rtype,
                    "resourceId": rid,
                })
                resource_map[rid] = res

        # Accumulate reverse edges: target_id -> [reverse_edge_dicts]
        reverse_map: dict[str, list[dict[str, str]]] = {}

        # BatchGetResourceConfig handles up to 100 at a time
        for batch_start in range(0, len(resource_keys), 100):
            batch = resource_keys[batch_start:batch_start + 100]
            try:
                response = await asyncio.to_thread(
                    client.batch_get_resource_config,
                    resourceKeys=batch,
                )

                for item in response.get("baseConfigurationItems", []):
                    rid = item.get("resourceId", "")
                    if not rid:
                        continue

                    relationships = self._extract_relationships(item)
                    resource_info = resource_map.get(rid, {})
                    source_rtype = str(item.get("resourceType", ""))

                    # Build reverse edges for upstream relationships
                    for rel in relationships:
                        if rel.get("direction") == "upstream":
                            target_id = rel["resource_id"]
                            reverse_edge = {
                                "resource_id": rid,
                                "relationship_type": f"reverse:{rel['relationship_type']}",
                                "resource_type": source_rtype,
                                "direction": "downstream",
                            }
                            reverse_map.setdefault(target_id, []).append(reverse_edge)

                    await cache_set_json(
                        f"aws:dependencies:{rid}",
                        {
                            "resource_id": rid,
                            "resource_type": source_rtype,
                            "name": str(resource_info.get("name", rid)),
                            "region": region,
                            "health_status": str(resource_info.get("status", "unknown")),
                            "service": str(resource_info.get("service", "")),
                            "relationships": relationships,
                        },
                        ttl=DEPENDENCY_CACHE_TTL,
                    )
                    count += 1

            except Exception:
                logger.error(
                    "BatchGetResourceConfig failed in %s", region, exc_info=True
                )

        # Post-process: build reverse relationships (e.g., cluster → services)
        await self._build_reverse_relationships(region, reverse_map)

        # Compute criticality scores after relationships are finalized
        await self._compute_criticality_scores(region, resource_keys)

        return count

    async def _compute_criticality_scores(
        self, region: str, resource_keys: list[dict[str, str]]
    ) -> None:
        """Compute criticality scores based on in-degree and resource type weight."""
        for rk in resource_keys:
            rid = rk["resourceId"]
            cache_key = f"aws:dependencies:{rid}"
            existing = await cache_get_json(cache_key)
            if not isinstance(existing, dict):
                continue

            # Count in-degree: how many relationships point TO this resource
            relationships = existing.get("relationships", [])
            in_degree = sum(
                1 for r in relationships
                if isinstance(r, dict) and r.get("direction") == "downstream"
            )

            rtype = existing.get("resource_type", "")
            type_weight = _TYPE_WEIGHTS.get(rtype, _DEFAULT_TYPE_WEIGHT)
            score = min(100, in_degree * 15 + type_weight)

            if score >= 50:
                severity = "critical"
            elif score >= 30:
                severity = "high"
            elif score >= 15:
                severity = "medium"
            else:
                severity = "low"

            existing["criticality_score"] = score
            existing["severity_level"] = severity
            await cache_set_json(cache_key, existing, ttl=DEPENDENCY_CACHE_TTL)

    async def _build_reverse_relationships(
        self, region: str, reverse_map: dict[str, list[dict[str, str]]]
    ) -> None:
        """Add reverse relationships so parent resources know about children.

        For example, when an ECS service references a cluster, we also add
        the service as a downstream relationship on the cluster's cache entry.
        """
        for target_id, reverse_edges in reverse_map.items():
            cache_key = f"aws:dependencies:{target_id}"
            existing = await cache_get_json(cache_key)
            if existing is None:
                continue  # Target not in cache — skip silently

            relationships = existing.get("relationships", [])
            # Dedup: check existing (resource_id, relationship_type) pairs
            existing_pairs = {
                (r.get("resource_id"), r.get("relationship_type"))
                for r in relationships
            }
            for edge in reverse_edges:
                pair = (edge["resource_id"], edge["relationship_type"])
                if pair not in existing_pairs:
                    relationships.append(edge)
                    existing_pairs.add(pair)

            existing["relationships"] = relationships
            await cache_set_json(cache_key, existing, ttl=DEPENDENCY_CACHE_TTL)

    def _extract_relationships(self, config_item: dict[str, Any]) -> list[dict[str, str]]:
        """Extract relationships from a Config configuration item."""
        relationships: list[dict[str, str]] = []

        for rel in config_item.get("relationships", []):
            if not isinstance(rel, dict):
                continue
            target_id = rel.get("resourceId", "")
            rel_type = rel.get("relationshipName", "related_to")
            if target_id:
                relationships.append({
                    "resource_id": target_id,
                    "relationship_type": rel_type,
                    "resource_type": rel.get("resourceType", ""),
                })

        # Supplement with configuration-derived relationships
        rtype = config_item.get("resourceType", "")
        config_str = config_item.get("configuration", "{}")
        try:
            cfg = json.loads(config_str) if isinstance(config_str, str) else config_str
        except (json.JSONDecodeError, TypeError):
            cfg = {}
        if isinstance(cfg, dict):
            relationships.extend(self._derive_relationships_from_config(rtype, cfg))

        return relationships

    def _derive_relationships_from_config(
        self, resource_type: str, cfg: dict[str, Any]
    ) -> list[dict[str, str]]:
        """Derive additional relationships from resource configuration data."""
        rels: list[dict[str, str]] = []

        if resource_type == "AWS::ECS::Cluster":
            # ECS Cluster → VPC via configuration.settings or capacityProviders
            # AWS Config returns PascalCase keys for ECS Cluster
            cluster_name = cfg.get("ClusterName") or cfg.get("clusterName", "")
            # Active services are tracked as downstream
            active_services = (
                cfg.get("ActiveServicesCount") or cfg.get("activeServicesCount", 0)
            )
            if active_services and cluster_name:
                # Services will link back; mark cluster as having downstream deps
                pass
            # Capacity providers (PascalCase: CapacityProviders)
            for cp in cfg.get("CapacityProviders") or cfg.get("capacityProviders", []):
                if isinstance(cp, str):
                    rels.append({
                        "resource_id": cp,
                        "relationship_type": "uses_capacity_provider",
                        "resource_type": "AWS::ECS::CapacityProvider",
                        "direction": "downstream",
                    })

        elif resource_type == "AWS::ECS::Service":
            # AWS Config returns PascalCase keys for ECS Service
            # ECS Service → Task Definition
            task_def = cfg.get("TaskDefinition") or cfg.get("taskDefinition", "")
            if task_def:
                rels.append({
                    "resource_id": task_def.rsplit("/", 1)[-1] if "/" in task_def else task_def,
                    "relationship_type": "uses_task_definition",
                    "resource_type": "AWS::ECS::TaskDefinition",
                    "direction": "downstream",
                })
            # ECS Service → Target Groups (load balancers)
            for lb in cfg.get("LoadBalancers") or cfg.get("loadBalancers", []):
                if isinstance(lb, dict):
                    tg_arn = (
                        lb.get("TargetGroupArn") or lb.get("targetGroupArn", "")
                    )
                    if tg_arn:
                        rels.append({
                            "resource_id": tg_arn,
                            "relationship_type": "registered_with",
                            "resource_type": "AWS::ElasticLoadBalancingV2::TargetGroup",
                            "direction": "upstream",
                        })
            # ECS Service → Cluster (PascalCase: Cluster, not clusterArn)
            cluster_arn = (
                cfg.get("Cluster") or cfg.get("clusterArn", "")
            )
            if cluster_arn:
                rels.append({
                    "resource_id": (
                        cluster_arn.rsplit("/", 1)[-1]
                        if "/" in cluster_arn
                        else cluster_arn
                    ),
                    "relationship_type": "runs_in_cluster",
                    "resource_type": "AWS::ECS::Cluster",
                    "direction": "upstream",
                })
            # Subnets and security groups (PascalCase nesting)
            net_cfg_outer = (
                cfg.get("NetworkConfiguration") or cfg.get("networkConfiguration", {})
            )
            net_cfg = (
                net_cfg_outer.get("AwsvpcConfiguration")
                or net_cfg_outer.get("awsvpcConfiguration", {})
            ) if isinstance(net_cfg_outer, dict) else {}
            if isinstance(net_cfg, dict):
                for subnet in net_cfg.get("Subnets") or net_cfg.get("subnets", []):
                    rels.append({
                        "resource_id": subnet,
                        "relationship_type": "uses_subnet",
                        "resource_type": "AWS::EC2::Subnet",
                        "direction": "downstream",
                    })
                for sg in (
                    net_cfg.get("SecurityGroups") or net_cfg.get("securityGroups", [])
                ):
                    rels.append({
                        "resource_id": sg,
                        "relationship_type": "uses_security_group",
                        "resource_type": "AWS::EC2::SecurityGroup",
                        "direction": "downstream",
                    })

        elif resource_type == "AWS::EC2::Instance":
            # Instance → VPC, Subnet, Security Groups
            # Try both PascalCase and camelCase (casing varies by resource type)
            vpc_id = cfg.get("VpcId") or cfg.get("vpcId", "")
            if vpc_id:
                rels.append({
                    "resource_id": vpc_id,
                    "relationship_type": "is_in_vpc",
                    "resource_type": "AWS::EC2::VPC",
                    "direction": "upstream",
                })
            subnet_id = cfg.get("SubnetId") or cfg.get("subnetId", "")
            if subnet_id:
                rels.append({
                    "resource_id": subnet_id,
                    "relationship_type": "is_in_subnet",
                    "resource_type": "AWS::EC2::Subnet",
                    "direction": "upstream",
                })
            for sg in cfg.get("SecurityGroups") or cfg.get("securityGroups", []):
                if isinstance(sg, dict):
                    sg_id = sg.get("GroupId") or sg.get("groupId", "")
                    if sg_id:
                        rels.append({
                            "resource_id": sg_id,
                            "relationship_type": "uses_security_group",
                            "resource_type": "AWS::EC2::SecurityGroup",
                            "direction": "downstream",
                        })

        elif resource_type == "AWS::Lambda::Function":
            # Lambda uses camelCase in AWS Config, but try both for safety
            role = cfg.get("role") or cfg.get("Role", "")
            if role:
                rels.append({
                    "resource_id": role,
                    "relationship_type": "assumes_role",
                    "resource_type": "AWS::IAM::Role",
                    "direction": "downstream",
                })
            vpc_cfg = cfg.get("vpcConfig") or cfg.get("VpcConfig", {})
            if isinstance(vpc_cfg, dict):
                vpc_id = vpc_cfg.get("vpcId") or vpc_cfg.get("VpcId", "")
                if vpc_id:
                    rels.append({
                        "resource_id": vpc_id,
                        "relationship_type": "is_in_vpc",
                        "resource_type": "AWS::EC2::VPC",
                        "direction": "upstream",
                    })
                for sg in (
                    vpc_cfg.get("securityGroupIds")
                    or vpc_cfg.get("SecurityGroupIds", [])
                ):
                    rels.append({
                        "resource_id": sg,
                        "relationship_type": "uses_security_group",
                        "resource_type": "AWS::EC2::SecurityGroup",
                        "direction": "downstream",
                    })

        elif resource_type == "AWS::OpenSearch::Domain":
            # OpenSearch uses PascalCase in AWS Config, try both for safety
            vpc_opts = cfg.get("VPCOptions") or cfg.get("vpcOptions") or cfg.get("vPCOptions", {})
            if isinstance(vpc_opts, dict):
                for sg in (
                    vpc_opts.get("SecurityGroupIds")
                    or vpc_opts.get("securityGroupIds", [])
                ):
                    rels.append({
                        "resource_id": sg,
                        "relationship_type": "uses_security_group",
                        "resource_type": "AWS::EC2::SecurityGroup",
                        "direction": "downstream",
                    })
                for subnet in (
                    vpc_opts.get("SubnetIds")
                    or vpc_opts.get("subnetIds", [])
                ):
                    rels.append({
                        "resource_id": subnet,
                        "relationship_type": "is_in_subnet",
                        "resource_type": "AWS::EC2::Subnet",
                        "direction": "upstream",
                    })

        elif resource_type == "AWS::ElasticLoadBalancingV2::LoadBalancer":
            # ALB/NLB uses camelCase in AWS Config, try both for safety
            for sg_item in cfg.get("securityGroups") or cfg.get("SecurityGroups", []):
                sg_id = ""
                if isinstance(sg_item, dict):
                    sg_id = sg_item.get("value") or sg_item.get("Value", "")
                elif isinstance(sg_item, str):
                    sg_id = sg_item
                if sg_id:
                    rels.append({
                        "resource_id": sg_id,
                        "relationship_type": "uses_security_group",
                        "resource_type": "AWS::EC2::SecurityGroup",
                        "direction": "downstream",
                    })
            vpc_id = cfg.get("vpcId") or cfg.get("VpcId", "")
            if vpc_id:
                rels.append({
                    "resource_id": vpc_id,
                    "relationship_type": "is_in_vpc",
                    "resource_type": "AWS::EC2::VPC",
                    "direction": "upstream",
                })
            for az in cfg.get("availabilityZones") or cfg.get("AvailabilityZones", []):
                if isinstance(az, dict):
                    subnet_id = az.get("subnetId") or az.get("SubnetId", "")
                    if subnet_id:
                        rels.append({
                            "resource_id": subnet_id,
                            "relationship_type": "is_in_subnet",
                            "resource_type": "AWS::EC2::Subnet",
                            "direction": "upstream",
                        })

        elif resource_type == "AWS::RDS::DBInstance":
            # RDS uses dual casing in AWS Config, try both for safety
            for sg in (
                cfg.get("VpcSecurityGroups") or cfg.get("vpcSecurityGroups", [])
            ):
                if isinstance(sg, dict):
                    sg_id = (
                        sg.get("VpcSecurityGroupId")
                        or sg.get("vpcSecurityGroupId", "")
                    )
                    if sg_id:
                        rels.append({
                            "resource_id": sg_id,
                            "relationship_type": "uses_security_group",
                            "resource_type": "AWS::EC2::SecurityGroup",
                            "direction": "downstream",
                        })
            for pg in (
                cfg.get("DBParameterGroups") or cfg.get("dbParameterGroups", [])
            ):
                if isinstance(pg, dict):
                    pg_name = (
                        pg.get("DBParameterGroupName")
                        or pg.get("dBParameterGroupName")
                        or pg.get("dbParameterGroupName", "")
                    )
                    if pg_name:
                        rels.append({
                            "resource_id": pg_name,
                            "relationship_type": "uses_parameter_group",
                            "resource_type": "AWS::RDS::DBParameterGroup",
                            "direction": "downstream",
                        })
            subnet_group = (
                cfg.get("DBSubnetGroup") or cfg.get("dbSubnetGroup") or {}
            )
            if isinstance(subnet_group, dict):
                sg_name = (
                    subnet_group.get("DBSubnetGroupName")
                    or subnet_group.get("dBSubnetGroupName")
                    or subnet_group.get("dbSubnetGroupName", "")
                )
                if sg_name:
                    rels.append({
                        "resource_id": sg_name,
                        "relationship_type": "uses_subnet_group",
                        "resource_type": "AWS::RDS::DBSubnetGroup",
                        "direction": "upstream",
                    })
            elif isinstance(subnet_group, str) and subnet_group:
                rels.append({
                    "resource_id": subnet_group,
                    "relationship_type": "uses_subnet_group",
                    "resource_type": "AWS::RDS::DBSubnetGroup",
                    "direction": "upstream",
                })

        elif resource_type == "AWS::CloudFront::Distribution":
            # CloudFront uses camelCase in AWS Config, try both for safety
            dist_cfg = (
                cfg.get("distributionConfig") or cfg.get("DistributionConfig", {})
            )
            if isinstance(dist_cfg, dict):
                origins = dist_cfg.get("origins") or dist_cfg.get("Origins", {})
                origin_items = []
                if isinstance(origins, dict):
                    origin_items = origins.get("items") or origins.get("Items", [])
                elif isinstance(origins, list):
                    origin_items = origins
                for origin in origin_items:
                    if isinstance(origin, dict):
                        domain = (
                            origin.get("domainName")
                            or origin.get("DomainName", "")
                        )
                        if domain:
                            rels.append({
                                "resource_id": domain,
                                "relationship_type": "has_origin",
                                "resource_type": "AWS::CloudFront::Origin",
                                "direction": "downstream",
                            })
            waf_acl = cfg.get("webACLId") or cfg.get("WebACLId", "")
            if waf_acl:
                rels.append({
                    "resource_id": waf_acl,
                    "relationship_type": "protected_by_waf",
                    "resource_type": "AWS::WAFv2::WebACL",
                    "direction": "upstream",
                })

        elif resource_type == "AWS::DynamoDB::Table":
            # DynamoDB uses PascalCase in AWS Config, try both for safety
            stream_spec = (
                cfg.get("StreamSpecification") or cfg.get("streamSpecification", {})
            )
            if isinstance(stream_spec, dict):
                stream_enabled = (
                    stream_spec.get("StreamEnabled")
                    or stream_spec.get("streamEnabled", False)
                )
                if stream_enabled:
                    stream_arn = (
                        cfg.get("LatestStreamArn")
                        or cfg.get("latestStreamArn", "")
                    )
                    if stream_arn:
                        rels.append({
                            "resource_id": stream_arn,
                            "relationship_type": "has_stream",
                            "resource_type": "AWS::DynamoDB::Stream",
                            "direction": "downstream",
                        })
                    else:
                        # Stream enabled but no ARN yet — mark as having streams
                        table_name = (
                            cfg.get("TableName") or cfg.get("tableName", "")
                        )
                        if table_name:
                            rels.append({
                                "resource_id": f"{table_name}/stream",
                                "relationship_type": "has_stream",
                                "resource_type": "AWS::DynamoDB::Stream",
                                "direction": "downstream",
                            })

        return rels
