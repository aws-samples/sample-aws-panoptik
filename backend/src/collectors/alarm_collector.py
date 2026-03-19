"""Alarm collector: CloudWatch DescribeAlarms."""

from __future__ import annotations

import logging
from typing import Any

from src.collectors.base_collector import BaseCollector
from src.models.alarm import Alarm
from src.services.cache_service import cache_set_json

logger = logging.getLogger(__name__)

ALARM_TTL = 120  # 2 minutes


def _parse_alarm(raw: dict[str, Any], region: str, account_id: str) -> Alarm:
    """Parse a CloudWatch alarm response into an Alarm model."""
    dimensions = raw.get("Dimensions", [])
    resource_id = ""
    if dimensions:
        resource_id = dimensions[0].get("Value", "")

    return Alarm(
        alarm_name=raw.get("AlarmName", ""),
        alarm_arn=raw.get("AlarmArn", ""),
        state=raw.get("StateValue", "INSUFFICIENT_DATA"),
        severity=_state_to_severity(raw.get("StateValue", "")),
        resource_id=resource_id,
        region=region,
        account_id=account_id,
        description=raw.get("AlarmDescription", ""),
        namespace=raw.get("Namespace", ""),
        metric_name=raw.get("MetricName", ""),
        threshold=raw.get("Threshold"),
        comparison_operator=raw.get("ComparisonOperator", ""),
        evaluation_periods=raw.get("EvaluationPeriods", 0),
        actions_enabled=raw.get("ActionsEnabled", True),
    )


def _state_to_severity(state: str) -> str:
    """Map CloudWatch alarm state to severity."""
    if state == "ALARM":
        return "critical"
    if state == "INSUFFICIENT_DATA":
        return "warning"
    return "ok"


class AlarmCollector(BaseCollector):
    """Collect CloudWatch alarms and store in Redis."""

    async def collect_region(
        self, client: Any, region: str, account_id: str
    ) -> list[Alarm]:
        """Collect all alarms in a region."""
        raw_alarms = await self.paginate_sync_call(
            client,
            "describe_alarms",
            result_key="MetricAlarms",
            token_key="NextToken",
            token_param="NextToken",
        )

        alarms: list[Alarm] = []
        for raw in raw_alarms:
            try:
                alarm = _parse_alarm(raw, region, account_id)
                alarms.append(alarm)
            except Exception:
                logger.warning("Failed to parse alarm in %s", region, exc_info=True)

        return alarms

    async def run(self) -> None:
        """Run full alarm collection across all accounts and regions."""
        accounts = self.get_accounts()
        if not accounts:
            logger.warning("No enabled accounts for alarm collection")
            return

        for account in accounts:
            account_id = account["account_id"]
            role_arn = account["role_arn"]
            external_id = account["external_id"]

            logger.info("Starting alarm collection for account %s", account_id)

            region_results = await self.collect_all_regions(
                "cloudwatch", account_id, role_arn, external_id, self.collect_region
            )

            total = 0
            for region, alarms in region_results.items():
                alarm_dicts = [a.model_dump() for a in alarms]
                await cache_set_json(
                    f"alarms:{account_id}:{region}", alarm_dicts, ttl=ALARM_TTL
                )
                total += len(alarms)

            logger.info(
                "Alarm collection complete for account %s: %d alarms",
                account_id, total,
            )
