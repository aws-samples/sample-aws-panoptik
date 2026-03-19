"""Metrics collector: CloudWatch GetMetricData background worker."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from src.collectors.base_collector import BaseCollector
from src.services.cache_service import cache_get_json, cache_set_json

logger = logging.getLogger(__name__)

METRICS_CACHE_TTL = 600  # 10 min (must exceed 5-min collection interval)

# Metric definitions per resource type for batch collection
BATCH_METRICS: dict[str, list[dict[str, str]]] = {
    "AWS::EC2::Instance": [
        {"namespace": "AWS/EC2", "metric": "CPUUtilization", "dim_name": "InstanceId"},
        {"namespace": "AWS/EC2", "metric": "StatusCheckFailed", "dim_name": "InstanceId"},
    ],
    "AWS::RDS::DBInstance": [
        {"namespace": "AWS/RDS", "metric": "CPUUtilization", "dim_name": "DBInstanceIdentifier"},
    ],
    "AWS::Lambda::Function": [
        {"namespace": "AWS/Lambda", "metric": "Errors", "dim_name": "FunctionName"},
    ],
}


class MetricsCollector(BaseCollector):
    """Collect CloudWatch metrics for resources with active alarms."""

    async def run(self) -> None:
        """Run metrics collection for resources that have active alarms."""
        accounts = self.get_accounts()
        if not accounts:
            logger.warning("No enabled accounts for metrics collection")
            return

        for account in accounts:
            account_id = account["account_id"]
            role_arn = account["role_arn"]
            external_id = account["external_id"]

            logger.info("Starting metrics collection for account %s", account_id)
            await self._collect_for_account(account_id, role_arn, external_id)

    async def _collect_for_account(
        self, account_id: str, role_arn: str, external_id: str
    ) -> None:
        """Collect metrics for all alarmed resources in an account."""
        regions = self.get_regions()
        total = 0

        for region in regions:
            try:
                alarmed = await self._get_alarmed_resources(account_id, region)
                if not alarmed:
                    continue

                client = await self.get_client_for_region(
                    "cloudwatch", account_id, region, role_arn, external_id
                )
                if client is None:
                    continue

                count = await self._collect_region_metrics(
                    client, alarmed, region, account_id
                )
                total += count
            except Exception:
                logger.error(
                    "Metrics collection failed for %s in %s",
                    account_id, region, exc_info=True,
                )

        logger.info(
            "Metrics collection complete for account %s: %d metric sets", account_id, total
        )

    async def _get_alarmed_resources(
        self, account_id: str, region: str
    ) -> list[dict[str, Any]]:
        """Get list of resources with active alarms from cache."""
        cached = await cache_get_json(f"alarms:{account_id}:{region}")
        if not isinstance(cached, list):
            return []

        resources: list[dict[str, Any]] = []
        seen: set[str] = set()
        for alarm in cached:
            if not isinstance(alarm, dict):
                continue
            rid = str(alarm.get("resource_id", ""))
            if rid and rid not in seen:
                seen.add(rid)
                resources.append({"resource_id": rid})

        return resources

    async def _collect_region_metrics(
        self,
        client: Any,
        resources: list[dict[str, Any]],
        region: str,
        account_id: str,
    ) -> int:
        """Collect metrics for a list of resources in a region."""
        count = 0
        end_time = datetime.now(tz=UTC)
        start_time = end_time - timedelta(hours=1)

        # Build queries in batches of up to 500
        queries: list[dict[str, Any]] = []
        query_map: list[tuple[str, str]] = []  # (resource_id, metric_name)

        for res in resources:
            rid = res["resource_id"]
            # Try to find resource type from cache
            res_data = await cache_get_json(f"resource:{account_id}:{rid}")
            if not isinstance(res_data, dict):
                continue
            rtype = str(res_data.get("resource_type", ""))
            metric_defs = BATCH_METRICS.get(rtype, [])

            for mdef in metric_defs:
                idx = len(queries)
                if idx >= 500:
                    break
                queries.append({
                    "Id": f"m{idx}",
                    "MetricStat": {
                        "Metric": {
                            "Namespace": mdef["namespace"],
                            "MetricName": mdef["metric"],
                            "Dimensions": [
                                {"Name": mdef["dim_name"], "Value": rid},
                            ],
                        },
                        "Period": 300,
                        "Stat": "Average",
                    },
                })
                query_map.append((rid, mdef["metric"]))

        if not queries:
            return 0

        try:
            response = await asyncio.to_thread(
                client.get_metric_data,
                MetricDataQueries=queries,
                StartTime=start_time,
                EndTime=end_time,
            )
            results = response.get("MetricDataResults", [])
            for i, result in enumerate(results):
                if i < len(query_map):
                    rid, metric_name = query_map[i]
                    timestamps = result.get("Timestamps", [])
                    values = result.get("Values", [])
                    if timestamps:
                        cache_key = f"aws:metrics:{rid}:1h:latest:{metric_name}"
                        await cache_set_json(
                            cache_key,
                            {"value": values[0] if values else 0, "timestamp": str(timestamps[0])},
                            ttl=METRICS_CACHE_TTL,
                        )
                        count += 1
        except Exception:
            logger.error("Batch metric fetch failed in %s", region, exc_info=True)

        return count
