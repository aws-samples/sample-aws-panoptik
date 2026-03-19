"""Resource collector: AWS Config SelectResourceConfig queries."""

from __future__ import annotations

import json
import logging
from typing import Any

from src.collectors.base_collector import BaseCollector
from src.models.resource import Resource, ResourceSummary
from src.services.cache_service import cache_get_json, cache_set_json
from src.utils.region_metadata import REGION_METADATA

logger = logging.getLogger(__name__)

RESOURCE_TTL = 600  # 10 minutes
REGION_SUMMARY_TTL = 600

# AWS Config SQL query for all resources
_CONFIG_QUERY = (
    "SELECT resourceId, resourceType, resourceName, "
    "awsRegion, accountId, arn, configuration, tags "
    "WHERE resourceType LIKE 'AWS::%'"
)


def _parse_resource(raw: dict[str, Any], account_id: str, region: str) -> Resource:
    """Parse an AWS Config result into a Resource model."""
    config_str = raw.get("configuration", "{}")
    try:
        configuration = json.loads(config_str) if isinstance(config_str, str) else config_str
    except (json.JSONDecodeError, TypeError):
        configuration = {}

    tags_raw = raw.get("tags", [])
    tags: dict[str, str] = {}
    if isinstance(tags_raw, list):
        for tag in tags_raw:
            if isinstance(tag, dict):
                tags[tag.get("key", tag.get("Key", ""))] = tag.get(
                    "value", tag.get("Value", "")
                )
    elif isinstance(tags_raw, dict):
        tags = {str(k): str(v) for k, v in tags_raw.items()}

    resource_type = raw.get("resourceType", "")
    service = resource_type.split("::")[1] if "::" in resource_type else ""
    name = raw.get("resourceName", "") or tags.get("Name", "")

    return Resource(
        resource_id=raw.get("resourceId", ""),
        resource_type=resource_type,
        region=raw.get("awsRegion", region),
        account_id=raw.get("accountId", account_id),
        name=name,
        service=service,
        status="active",
        tags=tags,
        arn=raw.get("arn", ""),
        configuration=configuration,
    )


class ResourceCollector(BaseCollector):
    """Collect resources from AWS Config and store in Redis."""

    async def collect_region(
        self, client: Any, region: str, account_id: str
    ) -> list[Resource]:
        """Collect all resources in a region via AWS Config."""
        raw_results = await self.paginate_sync_call(
            client,
            "select_resource_config",
            result_key="Results",
            token_key="NextToken",
            token_param="NextToken",
            Expression=_CONFIG_QUERY,
        )

        resources: list[Resource] = []
        for raw_str in raw_results:
            try:
                raw = json.loads(raw_str) if isinstance(raw_str, str) else raw_str
                resource = _parse_resource(raw, account_id, region)
                resources.append(resource)
            except Exception:
                logger.warning("Failed to parse resource in %s", region, exc_info=True)

        return resources

    async def run(self) -> None:
        """Run full resource collection across all accounts and regions."""
        accounts = self.get_accounts()
        if not accounts:
            logger.warning("No enabled accounts for resource collection")
            return

        for account in accounts:
            account_id = account["account_id"]
            role_arn = account["role_arn"]
            external_id = account["external_id"]

            logger.info("Starting resource collection for account %s", account_id)

            region_results = await self.collect_all_regions(
                "config", account_id, role_arn, external_id, self.collect_region
            )

            all_resources: list[Resource] = []
            for region, resources in region_results.items():
                # Cache resources per region
                summaries = [
                    ResourceSummary(**r.model_dump(include={
                        "resource_id", "resource_type", "region", "account_id",
                        "name", "service", "status", "tags",
                    })).model_dump()
                    for r in resources
                ]
                await cache_set_json(
                    f"resources:{account_id}:{region}", summaries, ttl=RESOURCE_TTL
                )

                # Cache individual resource details
                for r in resources:
                    await cache_set_json(
                        f"resource:{account_id}:{r.resource_id}",
                        r.model_dump(),
                        ttl=RESOURCE_TTL,
                    )

                all_resources.extend(resources)

            # Compute and cache region summaries
            await self._cache_region_summaries(account_id, region_results)

            logger.info(
                "Resource collection complete for account %s: %d resources",
                account_id, len(all_resources),
            )

    async def _cache_region_summaries(
        self, account_id: str, region_results: dict[str, list[Resource]]
    ) -> None:
        """Compute and cache region summaries from collected resources."""
        summaries = []
        for region_code, resources in region_results.items():
            meta = REGION_METADATA.get(region_code)
            if meta is None:
                continue

            service_counts: dict[str, int] = {}
            for r in resources:
                service_counts[r.service] = service_counts.get(r.service, 0) + 1

            top_service_names = sorted(
                service_counts, key=lambda s: service_counts[s], reverse=True
            )[:5]

            # Get alarm count from alarm cache — only count alarms matching known resources
            alarm_data = await cache_get_json(f"alarms:{account_id}:{region_code}")
            alarm_count = 0
            if isinstance(alarm_data, list):
                resource_ids = {r.resource_id for r in resources}
                alarm_count = sum(
                    1 for a in alarm_data
                    if isinstance(a, dict)
                    and a.get("state") == "ALARM"
                    and a.get("resource_id", "") in resource_ids
                )

            has_alarms = any(r.status != "active" for r in resources)
            health = "alarm" if has_alarms else ("healthy" if resources else "unknown")

            top_services = [
                {
                    "service_name": svc,
                    "resource_count": service_counts[svc],
                    "health_status": health,
                }
                for svc in top_service_names
            ]

            summaries.append({
                "region": region_code,
                "name": meta.name,
                "latitude": meta.latitude,
                "longitude": meta.longitude,
                "resource_count": len(resources),
                "alarm_count": alarm_count,
                "health_status": health,
                "top_services": top_services,
            })

        # Also add regions with zero resources
        for region_code, meta in REGION_METADATA.items():
            if region_code not in region_results:
                summaries.append({
                    "region": region_code,
                    "name": meta.name,
                    "latitude": meta.latitude,
                    "longitude": meta.longitude,
                    "resource_count": 0,
                    "alarm_count": 0,
                    "health_status": "unknown",
                    "top_services": [],
                })

        await cache_set_json(
            f"regions:{account_id}", summaries, ttl=REGION_SUMMARY_TTL
        )
