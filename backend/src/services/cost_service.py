"""Cost service: aggregation and retrieval of cost data from cache."""

from __future__ import annotations

import logging
from typing import Any, cast

from src.models.cost import (
    CostByRegion,
    CostByService,
    CostDataPoint,
    CostSummary,
    CostTrend,
)
from src.services.account_service import get_enabled_accounts
from src.services.cache_service import cache_get_json

logger = logging.getLogger(__name__)


def _to_float(val: object) -> float:
    """Safely convert a cache value to float."""
    try:
        return float(cast(Any, val))
    except (TypeError, ValueError):
        return 0.0


def _to_list(val: object) -> list[Any]:
    """Safely convert a cache value to list."""
    if isinstance(val, list):
        return val
    return []


class CostService:
    """Service for reading cost data from Redis cache."""

    async def get_cost_summary(
        self, account_id: str | None = None
    ) -> CostSummary:
        """Get cost summary from cache across all accounts."""
        all_by_service: dict[str, float] = {}
        all_by_region: dict[str, float] = {}
        total_daily = 0.0
        total_monthly = 0.0
        as_of = ""

        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        for account in accounts:
            aid = account.account_id

            daily = await cache_get_json(f"aws:costs:{aid}:daily")
            if isinstance(daily, dict):
                total_daily += _to_float(daily.get("total", 0))
                as_of = str(daily.get("as_of", as_of))
                for svc in _to_list(daily.get("by_service", [])):
                    if isinstance(svc, dict):
                        name = str(svc.get("service_name", ""))
                        all_by_service[name] = all_by_service.get(name, 0) + _to_float(
                            svc.get("amount", 0)
                        )

            monthly = await cache_get_json(f"aws:costs:{aid}:monthly")
            if isinstance(monthly, dict):
                total_monthly += _to_float(monthly.get("total", 0))

            by_region_data = await cache_get_json(f"aws:costs:{aid}:by-region")
            if isinstance(by_region_data, list):
                for item in by_region_data:
                    if isinstance(item, dict):
                        region = str(item.get("region", ""))
                        all_by_region[region] = all_by_region.get(region, 0) + _to_float(
                            item.get("amount", 0)
                        )

        return CostSummary(
            total_daily=total_daily,
            total_monthly=total_monthly,
            by_service=[
                CostByService(service_name=k, amount=v)
                for k, v in sorted(all_by_service.items(), key=lambda x: -x[1])
            ],
            by_region=[
                CostByRegion(region=k, amount=v)
                for k, v in sorted(all_by_region.items(), key=lambda x: -x[1])
            ],
            as_of=as_of,
        )

    async def get_cost_trend(
        self,
        period: str = "30d",
        account_id: str | None = None,
        service: str | None = None,
    ) -> CostTrend:
        """Get cost trend data from cache, optionally filtered by service."""
        all_points: dict[str, float] = {}

        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        for account in accounts:
            aid = account.account_id
            cached = await cache_get_json(f"aws:costs:{aid}:daily")
            if isinstance(cached, dict):
                if service:
                    # Use per-service daily breakdown if available
                    daily_by_svc = cached.get("daily_by_service", {})
                    if isinstance(daily_by_svc, dict):
                        # Case-insensitive match on service name
                        svc_lower = service.lower()
                        for svc_name, points in daily_by_svc.items():
                            if svc_name.lower() == svc_lower:
                                for point in _to_list(points):
                                    if isinstance(point, dict):
                                        date = str(point.get("date", ""))
                                        all_points[date] = all_points.get(
                                            date, 0
                                        ) + _to_float(point.get("amount", 0))
                                break
                else:
                    for point in _to_list(cached.get("data_points", [])):
                        if isinstance(point, dict):
                            date = str(point.get("date", ""))
                            all_points[date] = all_points.get(date, 0) + _to_float(
                                point.get("amount", 0)
                            )

        data_points = [
            CostDataPoint(date=k, amount=v) for k, v in sorted(all_points.items())
        ]

        return CostTrend(period=period, data_points=data_points)

    async def get_region_daily_costs(self) -> dict[str, float]:
        """Get daily cost per region for map overlay."""
        summary = await self.get_cost_summary()
        return {r.region: r.amount for r in summary.by_region}
