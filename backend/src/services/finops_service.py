"""FinOps service: filtering, sorting, dismiss, summary from Redis cache."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any, cast

from src.models.finops import (
    DismissResponse,
    FinOpsSummary,
    Recommendation,
    RecommendationList,
    RecommendationType,
    SavingsByType,
)
from src.services.account_service import get_enabled_accounts
from src.services.cache_service import cache_get_json, get_redis_client

logger = logging.getLogger(__name__)

# Risk weights for sorting
_RISK_WEIGHT: dict[str, int] = {"low": 1, "medium": 2, "high": 3}


def _to_recommendations(raw: object) -> list[dict[str, Any]]:
    """Safely convert cached data to a list of recommendation dicts."""
    if isinstance(raw, list):
        return [r for r in raw if isinstance(r, dict)]
    return []


class FinOpsService:
    """Service for FinOps recommendation retrieval and management."""

    async def get_recommendations(
        self,
        type_filter: str | None = None,
        min_savings: float | None = None,
        sort_by: str = "savings",
        sort_order: str = "desc",
        account_id: str | None = None,
    ) -> RecommendationList:
        """Get filtered and sorted recommendations from cache."""
        all_recs: list[dict[str, Any]] = []

        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        for account in accounts:
            aid = account.account_id
            cached = await cache_get_json(f"finops:recommendations:{aid}")
            recs = _to_recommendations(cached)

            # Exclude dismissed
            dismissed_ids = await self._get_dismissed_ids(aid)
            recs = [r for r in recs if r.get("id") not in dismissed_ids]

            all_recs.extend(recs)

        total = len(all_recs)

        # Filter by type
        if type_filter:
            all_recs = [r for r in all_recs if r.get("type") == type_filter]

        # Filter by min savings
        if min_savings is not None:
            all_recs = [
                r for r in all_recs if float(r.get("estimated_savings", 0)) >= min_savings
            ]

        filtered_total = len(all_recs)

        # Sort
        reverse = sort_order == "desc"
        if sort_by == "savings":
            all_recs.sort(key=lambda r: float(r.get("estimated_savings", 0)), reverse=reverse)
        elif sort_by == "risk":
            all_recs.sort(
                key=lambda r: _RISK_WEIGHT.get(str(r.get("risk_level", "low")), 1),
                reverse=reverse,
            )
        elif sort_by == "type":
            all_recs.sort(key=lambda r: str(r.get("type", "")), reverse=reverse)

        recommendations = [Recommendation(**r) for r in all_recs]

        return RecommendationList(
            recommendations=recommendations,
            total=total,
            filtered_total=filtered_total,
        )

    async def get_recommendation_detail(
        self, recommendation_id: str, account_id: str | None = None
    ) -> Recommendation | None:
        """Get a single recommendation by ID from cache."""
        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        for account in accounts:
            aid = account.account_id
            cached = await cache_get_json(f"finops:recommendations:{aid}")
            recs = _to_recommendations(cached)
            for r in recs:
                if r.get("id") == recommendation_id:
                    return Recommendation(**r)
        return None

    async def dismiss_recommendation(
        self, recommendation_id: str, account_id: str
    ) -> DismissResponse:
        """Dismiss a recommendation by storing its ID in a Redis hash.

        Uses hset directly with NO TTL so dismissals persist indefinitely.
        """
        client = await get_redis_client()
        if client is not None:
            key = f"finops:dismissed:{account_id}"
            await client.hset(key, recommendation_id, datetime.now(tz=UTC).isoformat())  # type: ignore[misc]
        return DismissResponse(id=recommendation_id, dismissed=True)

    async def get_summary(self, account_id: str | None = None) -> FinOpsSummary:
        """Aggregate savings summary from cached recommendations."""
        by_type: dict[str, dict[str, float]] = {}
        total_savings = 0.0
        realized = 0.0

        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        for account in accounts:
            aid = account.account_id
            cached = await cache_get_json(f"finops:recommendations:{aid}")
            recs = _to_recommendations(cached)
            dismissed_ids = await self._get_dismissed_ids(aid)

            for r in recs:
                rec_type = str(r.get("type", ""))
                savings = float(r.get("estimated_savings", 0))

                if r.get("id") in dismissed_ids:
                    realized += savings
                    continue

                total_savings += savings
                if rec_type not in by_type:
                    by_type[rec_type] = {"count": 0, "savings": 0.0}
                by_type[rec_type]["count"] += 1
                by_type[rec_type]["savings"] += savings

        type_breakdown = []
        for rec_type, data in by_type.items():
            try:
                rt = RecommendationType(rec_type)
            except ValueError:
                continue
            type_breakdown.append(
                SavingsByType(
                    type=rt,
                    count=int(data["count"]),
                    savings=round(data["savings"], 2),
                )
            )

        return FinOpsSummary(
            total_potential_savings=round(total_savings, 2),
            realized_savings=round(realized, 2),
            recommendation_count=sum(int(d["count"]) for d in by_type.values()),
            by_type=type_breakdown,
            as_of=datetime.now(tz=UTC).isoformat(),
        )

    async def _get_dismissed_ids(self, account_id: str) -> set[str]:
        """Get set of dismissed recommendation IDs for an account."""
        client = await get_redis_client()
        if client is None:
            return set()
        try:
            result = await client.hgetall(f"finops:dismissed:{account_id}")  # type: ignore[misc]
            return set(cast(dict[str, str], result).keys())
        except Exception:
            logger.warning(
                "Failed to get dismissed IDs for account %s", account_id, exc_info=True
            )
            return set()
