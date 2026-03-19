"""Capacity collector: CloudWatch metric history + linear regression forecasting."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from src.collectors.base_collector import BaseCollector
from src.services.cache_service import cache_get_json, cache_set_json
from src.services.capacity_service import (
    days_until_threshold,
    linear_regression,
    urgency_from_days,
)

logger = logging.getLogger(__name__)

CAPACITY_CACHE_TTL = 2100  # 35 min (must exceed 30-min collection interval)

# Metrics to forecast per resource type, with thresholds
CAPACITY_METRICS: dict[str, list[dict[str, Any]]] = {
    "AWS::EC2::Instance": [
        {
            "namespace": "AWS/EC2",
            "metric": "CPUUtilization",
            "dim_name": "InstanceId",
            "threshold": 90.0,
            "unit": "%",
            "action": "Consider upgrading instance type or adding Auto Scaling",
        },
    ],
    "AWS::RDS::DBInstance": [
        {
            "namespace": "AWS/RDS",
            "metric": "CPUUtilization",
            "dim_name": "DBInstanceIdentifier",
            "threshold": 85.0,
            "unit": "%",
            "action": "Consider upgrading RDS instance class",
        },
        {
            "namespace": "AWS/RDS",
            "metric": "FreeStorageSpace",
            "dim_name": "DBInstanceIdentifier",
            "threshold": 5_000_000_000,  # 5 GB in bytes - breach when BELOW
            "threshold_direction": "below",
            "unit": "bytes",
            "action": "Increase allocated storage or enable auto-scaling storage",
        },
    ],
    "AWS::ECS::Service": [
        {
            "namespace": "AWS/ECS",
            "metric": "CPUUtilization",
            "dim_name": "ServiceName",
            "threshold": 85.0,
            "unit": "%",
            "action": "Increase desired task count or enable ECS auto-scaling",
        },
        {
            "namespace": "AWS/ECS",
            "metric": "MemoryUtilization",
            "dim_name": "ServiceName",
            "threshold": 85.0,
            "unit": "%",
            "action": "Increase task memory allocation or add more tasks",
        },
    ],
    "AWS::Lambda::Function": [
        {
            "namespace": "AWS/Lambda",
            "metric": "ConcurrentExecutions",
            "dim_name": "FunctionName",
            "threshold": 900.0,  # Default concurrent limit is 1000
            "unit": "count",
            "action": "Request Lambda concurrency limit increase",
        },
    ],
}

# Lookback: 30 days of daily data points
LOOKBACK_DAYS = 30
POINTS_PER_DAY = 1  # daily granularity
FORECAST_HORIZON_DAYS = 90


class CapacityCollector(BaseCollector):
    """Collect CloudWatch metric history and compute linear forecasts."""

    async def run(self) -> None:
        """Run capacity collection for all accounts."""
        accounts = self.get_accounts()
        if not accounts:
            logger.warning("No enabled accounts for capacity collection")
            return

        for account in accounts:
            account_id = account["account_id"]
            role_arn = account["role_arn"]
            external_id = account["external_id"]

            logger.info("Starting capacity collection for account %s", account_id)
            try:
                await self._collect_for_account(account_id, role_arn, external_id)
            except Exception:
                logger.error(
                    "Capacity collection failed for account %s",
                    account_id,
                    exc_info=True,
                )

    async def _collect_for_account(
        self, account_id: str, role_arn: str, external_id: str
    ) -> None:
        """Collect forecasts for all resources in an account."""
        all_alerts: list[dict[str, Any]] = []
        regions = self.get_regions()
        total_forecasts = 0

        for region in regions:
            try:
                resources = await self._get_resources_for_region(account_id, region)
                if not resources:
                    continue

                client = await self.get_client_for_region(
                    "cloudwatch", account_id, region, role_arn, external_id
                )
                if client is None:
                    continue

                for resource in resources:
                    resource_id = resource.get("resource_id", "")
                    resource_type = resource.get("resource_type", "")
                    resource_name = resource.get("name", resource_id)

                    metric_defs = CAPACITY_METRICS.get(resource_type, [])
                    for mdef in metric_defs:
                        forecast, alert = await self._compute_forecast(
                            client,
                            resource_id,
                            resource_name,
                            resource_type,
                            region,
                            account_id,
                            mdef,
                        )
                        if forecast:
                            cache_key = (
                                f"capacity:forecast:{account_id}"
                                f":{resource_id}:{mdef['metric']}"
                            )
                            await cache_set_json(
                                cache_key,
                                forecast,
                                ttl=CAPACITY_CACHE_TTL,
                            )
                            total_forecasts += 1

                        if alert:
                            all_alerts.append(alert)

            except Exception:
                logger.error(
                    "Capacity collection failed for %s in %s",
                    account_id,
                    region,
                    exc_info=True,
                )

        # Cache all alerts for this account
        await cache_set_json(
            f"capacity:alerts:{account_id}",
            all_alerts,
            ttl=CAPACITY_CACHE_TTL,
        )

        logger.info(
            "Capacity collection complete for account %s: %d forecasts, %d alerts",
            account_id,
            total_forecasts,
            len(all_alerts),
        )

    async def _get_resources_for_region(
        self, account_id: str, region: str
    ) -> list[dict[str, Any]]:
        """Get resources from cache that have capacity metrics defined."""
        cached = await cache_get_json(f"resources:{account_id}:{region}")
        if not isinstance(cached, list):
            return []

        resources: list[dict[str, Any]] = []
        for item in cached:
            if not isinstance(item, dict):
                continue
            rtype = str(item.get("resource_type", ""))
            if rtype in CAPACITY_METRICS:
                resources.append(item)

        return resources

    async def _compute_forecast(
        self,
        client: Any,
        resource_id: str,
        resource_name: str,
        resource_type: str,
        region: str,
        account_id: str,
        metric_def: dict[str, Any],
    ) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
        """Fetch metric history and compute linear forecast.

        Returns (forecast_dict, alert_dict) - either may be None.
        """
        try:
            end_time = datetime.now(tz=UTC)
            start_time = end_time - timedelta(days=LOOKBACK_DAYS)

            dim_value = resource_name if resource_name else resource_id

            response = await asyncio.to_thread(
                client.get_metric_data,
                MetricDataQueries=[
                    {
                        "Id": "m0",
                        "MetricStat": {
                            "Metric": {
                                "Namespace": metric_def["namespace"],
                                "MetricName": metric_def["metric"],
                                "Dimensions": [
                                    {
                                        "Name": metric_def["dim_name"],
                                        "Value": dim_value,
                                    },
                                ],
                            },
                            "Period": 86400,  # daily
                            "Stat": "Average",
                        },
                    },
                ],
                StartTime=start_time,
                EndTime=end_time,
            )

            results = response.get("MetricDataResults", [])
            if not results:
                return None, None

            timestamps = results[0].get("Timestamps", [])
            values = results[0].get("Values", [])

            if len(values) < 3:
                return None, None

            # Sort by timestamp ascending
            paired = sorted(zip(timestamps, values, strict=False))
            sorted_values = [p[1] for p in paired]

            # Compute linear regression
            slope, intercept = linear_regression(sorted_values)

            # Generate historical data points
            data_points = []
            for ts, val in paired:
                ts_str = ts.isoformat() if hasattr(ts, "isoformat") else str(ts)
                data_points.append({
                    "timestamp": ts_str,
                    "value": round(val, 2),
                    "is_forecast": False,
                })

            # Generate forecast data points
            n = len(sorted_values)
            current_value = sorted_values[-1]
            for i in range(1, FORECAST_HORIZON_DAYS + 1):
                forecast_time = end_time + timedelta(days=i)
                forecast_value = intercept + slope * (n - 1 + i)
                # Clamp to non-negative for percentage metrics
                forecast_value = max(0.0, forecast_value)
                data_points.append({
                    "timestamp": forecast_time.isoformat(),
                    "value": round(forecast_value, 2),
                    "is_forecast": True,
                })

            # Determine threshold breach
            threshold = float(metric_def["threshold"])
            direction = metric_def.get("threshold_direction", "above")

            breach_days: float | None = None
            if direction == "below":
                # Breach when value drops BELOW threshold (e.g., FreeStorageSpace)
                if slope < 0:
                    breach_days = days_until_threshold(
                        current_value, -slope, current_value - threshold, POINTS_PER_DAY
                    )
            else:
                # Breach when value goes ABOVE threshold (e.g., CPUUtilization)
                if slope > 0:
                    breach_days = days_until_threshold(
                        current_value, slope, threshold, POINTS_PER_DAY
                    )

            forecast_dict = {
                "resource_id": resource_id,
                "resource_type": resource_type,
                "metric_name": metric_def["metric"],
                "region": region,
                "account_id": account_id,
                "horizon": "90d",
                "data_points": data_points,
                "threshold": threshold,
                "days_until_breach": breach_days,
                "slope": round(slope, 6),
            }

            # Generate alert if breach is predicted within 90 days
            alert_dict = None
            if breach_days is not None and breach_days <= 90:
                alert_dict = {
                    "resource_id": resource_id,
                    "resource_type": resource_type,
                    "metric_name": metric_def["metric"],
                    "region": region,
                    "account_id": account_id,
                    "current_value": round(current_value, 2),
                    "threshold": threshold,
                    "days_until_breach": breach_days,
                    "urgency": urgency_from_days(breach_days).value,
                    "recommended_action": metric_def.get("action", ""),
                    "created_at": datetime.now(tz=UTC).isoformat(),
                }

            return forecast_dict, alert_dict

        except Exception:
            logger.error(
                "Forecast computation failed for %s:%s in %s",
                resource_id,
                metric_def["metric"],
                region,
                exc_info=True,
            )
            return None, None
