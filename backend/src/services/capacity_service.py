"""Capacity service: forecast retrieval and alert aggregation from Redis cache."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from src.models.capacity import (
    AlertsByUrgency,
    CapacityAlert,
    CapacityAlertList,
    CapacitySummary,
    ForecastResponse,
    UrgencyLevel,
)
from src.services.account_service import get_enabled_accounts
from src.services.cache_service import cache_get_json

logger = logging.getLogger(__name__)


def linear_regression(values: list[float]) -> tuple[float, float]:
    """Compute simple least-squares linear regression (y = mx + b).

    Returns (slope, intercept).
    """
    n = len(values)
    if n < 2:
        return 0.0, values[0] if values else 0.0

    sum_x = 0.0
    sum_y = 0.0
    sum_xy = 0.0
    sum_x2 = 0.0

    for i, y in enumerate(values):
        x = float(i)
        sum_x += x
        sum_y += y
        sum_xy += x * y
        sum_x2 += x * x

    denominator = n * sum_x2 - sum_x * sum_x
    if abs(denominator) < 1e-10:
        return 0.0, sum_y / n

    slope = (n * sum_xy - sum_x * sum_y) / denominator
    intercept = (sum_y - slope * sum_x) / n
    return slope, intercept


def days_until_threshold(
    current_value: float, slope_per_point: float, threshold: float, points_per_day: float
) -> float | None:
    """Calculate days until threshold is breached.

    Returns None if trend is moving away from threshold or slope is ~zero.
    """
    if abs(slope_per_point) < 1e-10:
        return None

    points_to_threshold = (threshold - current_value) / slope_per_point
    if points_to_threshold <= 0:
        return None

    days = points_to_threshold / points_per_day
    return round(days, 1)


def urgency_from_days(days: float) -> UrgencyLevel:
    """Map days-until-breach to urgency level."""
    if days < 7:
        return UrgencyLevel.CRITICAL
    if days < 30:
        return UrgencyLevel.WARNING
    return UrgencyLevel.INFO


class CapacityService:
    """Service for capacity forecast retrieval and alert management."""

    async def get_forecast(
        self,
        resource_id: str,
        metric: str = "CPUUtilization",
        horizon: str = "30d",
        account_id: str | None = None,
    ) -> ForecastResponse:
        """Get forecast for a specific resource metric from cache."""
        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        for account in accounts:
            aid = account.account_id
            cache_key = f"capacity:forecast:{aid}:{resource_id}:{metric}"
            cached = await cache_get_json(cache_key)
            if isinstance(cached, dict):
                return ForecastResponse.model_validate(cached)

        return ForecastResponse(
            resource_id=resource_id,
            metric_name=metric,
            horizon=horizon,
        )

    async def get_alerts(
        self,
        account_id: str | None = None,
        min_urgency: str | None = None,
    ) -> CapacityAlertList:
        """Get capacity alerts from cache, sorted by days_until_breach ascending."""
        all_alerts: list[dict[str, Any]] = []

        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        for account in accounts:
            aid = account.account_id
            cached = await cache_get_json(f"capacity:alerts:{aid}")
            if isinstance(cached, list):
                for item in cached:
                    if isinstance(item, dict):
                        all_alerts.append(item)

        # Filter by min urgency
        if min_urgency:
            urgency_order = {"critical": 0, "warning": 1, "info": 2}
            min_level = urgency_order.get(min_urgency, 2)
            all_alerts = [
                a for a in all_alerts
                if urgency_order.get(str(a.get("urgency", "info")), 2) <= min_level
            ]

        # Sort by days_until_breach ascending (most urgent first)
        all_alerts.sort(key=lambda a: float(a.get("days_until_breach", 999)))

        alerts = [CapacityAlert(**a) for a in all_alerts]
        return CapacityAlertList(alerts=alerts, total=len(alerts))

    async def get_summary(self, account_id: str | None = None) -> CapacitySummary:
        """Aggregate capacity alert summary."""
        alert_list = await self.get_alerts(account_id=account_id)
        alerts = alert_list.alerts

        critical = sum(1 for a in alerts if a.urgency == UrgencyLevel.CRITICAL)
        warning = sum(1 for a in alerts if a.urgency == UrgencyLevel.WARNING)
        info = sum(1 for a in alerts if a.urgency == UrgencyLevel.INFO)

        by_urgency = [
            AlertsByUrgency(urgency=UrgencyLevel.CRITICAL, count=critical),
            AlertsByUrgency(urgency=UrgencyLevel.WARNING, count=warning),
            AlertsByUrgency(urgency=UrgencyLevel.INFO, count=info),
        ]

        return CapacitySummary(
            total_alerts=len(alerts),
            critical_count=critical,
            warning_count=warning,
            info_count=info,
            by_urgency=by_urgency,
            as_of=datetime.now(tz=UTC).isoformat(),
        )
