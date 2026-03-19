"""Cost collector: Cost Explorer GetCostAndUsage background worker."""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from src.collectors.base_collector import BaseCollector
from src.services.cache_service import cache_set_json

logger = logging.getLogger(__name__)

COST_CACHE_TTL = 2100  # 35 min (must exceed 30-min collection interval)


class CostCollector(BaseCollector):
    """Collect cost data from Cost Explorer and store in Redis."""

    async def run(self) -> None:
        """Run cost collection across all accounts."""
        accounts = self.get_accounts()
        if not accounts:
            logger.warning("No enabled accounts for cost collection")
            return

        for account in accounts:
            account_id = account["account_id"]
            role_arn = account["role_arn"]
            external_id = account["external_id"]

            logger.info("Starting cost collection for account %s", account_id)
            try:
                await self._collect_for_account(account_id, role_arn, external_id)
            except Exception:
                logger.error(
                    "Cost collection failed for account %s", account_id, exc_info=True
                )

    async def _collect_for_account(
        self, account_id: str, role_arn: str, external_id: str
    ) -> None:
        """Collect daily and monthly cost data for an account."""
        # Cost Explorer is a global service, use us-east-1
        try:
            client = await self.get_client_for_region(
                "ce", account_id, "us-east-1", role_arn, external_id
            )
        except Exception:
            logger.warning(
                "Cannot access Cost Explorer for account %s. "
                "Ensure ce:GetCostAndUsage permission is granted.",
                account_id,
                exc_info=True,
            )
            return

        if client is None:
            logger.warning("Cost Explorer client unavailable for account %s", account_id)
            return

        now = datetime.now(tz=UTC)
        as_of = now.isoformat()

        # Daily cost: last 30 days grouped by SERVICE
        await self._collect_daily_by_service(client, account_id, now, as_of)

        # Monthly cost: last 3 months
        await self._collect_monthly(client, account_id, now, as_of)

        # By region: last 30 days
        await self._collect_by_region(client, account_id, now, as_of)

        logger.info("Cost collection complete for account %s", account_id)

    async def _collect_daily_by_service(
        self, client: Any, account_id: str, now: datetime, as_of: str
    ) -> None:
        """Collect daily cost grouped by service for last 30 days."""
        start_date = (now - timedelta(days=30)).strftime("%Y-%m-%d")
        end_date = now.strftime("%Y-%m-%d")

        try:
            response = await asyncio.to_thread(
                client.get_cost_and_usage,
                TimePeriod={"Start": start_date, "End": end_date},
                Granularity="DAILY",
                Metrics=["UnblendedCost"],
                GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
            )

            data_points: list[dict[str, Any]] = []
            by_service: dict[str, float] = {}
            daily_by_service: dict[str, list[dict[str, Any]]] = {}
            total = 0.0

            for result in response.get("ResultsByTime", []):
                date = result.get("TimePeriod", {}).get("Start", "")
                day_total = 0.0
                for group in result.get("Groups", []):
                    svc_name = group.get("Keys", [""])[0]
                    amount = float(
                        group.get("Metrics", {}).get("UnblendedCost", {}).get("Amount", 0)
                    )
                    by_service[svc_name] = by_service.get(svc_name, 0) + amount
                    daily_by_service.setdefault(svc_name, []).append(
                        {"date": date, "amount": round(amount, 4)}
                    )
                    day_total += amount

                data_points.append({"date": date, "amount": round(day_total, 4)})
                total += day_total

            # Cache daily data
            num_days = max(len(data_points), 1)
            await cache_set_json(
                f"aws:costs:{account_id}:daily",
                {
                    "total": round(total / num_days, 2) if data_points else 0,
                    "as_of": as_of,
                    "by_service": [
                        {"service_name": k, "amount": round(v / num_days, 4)}
                        for k, v in sorted(by_service.items(), key=lambda x: -x[1])
                    ],
                    "data_points": data_points,
                    "daily_by_service": daily_by_service,
                },
                ttl=COST_CACHE_TTL,
            )
        except Exception as e:
            error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
            if error_code == "AccessDeniedException":
                logger.warning(
                    "Cost Explorer access denied for account %s. "
                    "Check ce:GetCostAndUsage permission.",
                    account_id,
                )
            else:
                logger.error(
                    "Failed to collect daily costs for %s", account_id, exc_info=True
                )

    async def _collect_monthly(
        self, client: Any, account_id: str, now: datetime, as_of: str
    ) -> None:
        """Collect monthly cost for last 3 months."""
        # Start from first of 3 months ago
        start_month = now.replace(day=1) - timedelta(days=90)
        start_date = start_month.replace(day=1).strftime("%Y-%m-%d")
        end_date = now.strftime("%Y-%m-%d")

        try:
            response = await asyncio.to_thread(
                client.get_cost_and_usage,
                TimePeriod={"Start": start_date, "End": end_date},
                Granularity="MONTHLY",
                Metrics=["UnblendedCost"],
            )

            total = 0.0
            for result in response.get("ResultsByTime", []):
                amount = float(
                    result.get("Total", {})
                    .get("UnblendedCost", {})
                    .get("Amount", 0)
                )
                total += amount

            await cache_set_json(
                f"aws:costs:{account_id}:monthly",
                {"total": round(total, 2), "as_of": as_of},
                ttl=COST_CACHE_TTL,
            )
        except Exception:
            logger.error("Failed to collect monthly costs for %s", account_id, exc_info=True)

    async def _collect_by_region(
        self, client: Any, account_id: str, now: datetime, as_of: str
    ) -> None:
        """Collect cost grouped by region for last 30 days."""
        start_date = (now - timedelta(days=30)).strftime("%Y-%m-%d")
        end_date = now.strftime("%Y-%m-%d")

        try:
            response = await asyncio.to_thread(
                client.get_cost_and_usage,
                TimePeriod={"Start": start_date, "End": end_date},
                Granularity="MONTHLY",
                Metrics=["UnblendedCost"],
                GroupBy=[{"Type": "DIMENSION", "Key": "REGION"}],
            )

            by_region: dict[str, float] = {}
            for result in response.get("ResultsByTime", []):
                for group in result.get("Groups", []):
                    region = group.get("Keys", [""])[0]
                    amount = float(
                        group.get("Metrics", {}).get("UnblendedCost", {}).get("Amount", 0)
                    )
                    by_region[region] = by_region.get(region, 0) + amount

            region_list = [
                {"region": k, "amount": round(v, 4)}
                for k, v in sorted(by_region.items(), key=lambda x: -x[1])
            ]

            await cache_set_json(
                f"aws:costs:{account_id}:by-region",
                region_list,
                ttl=COST_CACHE_TTL,
            )
        except Exception:
            logger.error(
                "Failed to collect region costs for %s", account_id, exc_info=True
            )
