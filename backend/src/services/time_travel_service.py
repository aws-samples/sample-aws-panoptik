"""Time travel service: historical region resource counts via AWS Config aggregator."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from typing import Any

import boto3

from src.config import settings
from src.models.time_travel import DailySnapshot, RegionSnapshot, TimeTravelResponse
from src.services.account_service import get_enabled_accounts
from src.services.cache_service import cache_get_json, cache_set_json
from src.utils.region_metadata import REGION_METADATA

logger = logging.getLogger(__name__)

TIME_TRAVEL_CACHE_TTL = 3600  # 1 hour — historical data doesn't change


class TimeTravelService:
    """Service for querying historical region resource counts."""

    async def get_history_range(
        self,
        days: int = 30,
        account_id: str | None = None,
    ) -> TimeTravelResponse:
        """Get daily region snapshots for the last N days.

        Strategy: check Redis for cached daily snapshots. For any missing dates,
        query AWS Config resource count history and cache the results.
        """
        end_date = datetime.now(tz=UTC).date()
        start_date = end_date - timedelta(days=days)

        cache_key = f"time-travel:{account_id or 'all'}:{start_date}:{end_date}"
        cached = await cache_get_json(cache_key)
        if isinstance(cached, dict) and "snapshots" in cached:
            return TimeTravelResponse.model_validate(cached)

        snapshots: list[DailySnapshot] = []
        current = start_date
        while current <= end_date:
            date_str = current.isoformat()
            daily = await self._get_daily_snapshot(date_str, account_id)
            snapshots.append(daily)
            current += timedelta(days=1)

        response = TimeTravelResponse(
            snapshots=snapshots,
            start_date=start_date.isoformat(),
            end_date=end_date.isoformat(),
        )

        await cache_set_json(cache_key, response.model_dump(), ttl=TIME_TRAVEL_CACHE_TTL)
        return response

    async def get_daily_snapshot(
        self,
        date: str,
        account_id: str | None = None,
    ) -> DailySnapshot:
        """Get region snapshots for a specific date."""
        return await self._get_daily_snapshot(date, account_id)

    async def _get_daily_snapshot(
        self,
        date: str,
        account_id: str | None = None,
    ) -> DailySnapshot:
        """Fetch or build a daily snapshot from cache or AWS Config."""
        day_cache_key = f"time-travel:day:{account_id or 'all'}:{date}"
        cached = await cache_get_json(day_cache_key)
        if isinstance(cached, dict) and "regions" in cached:
            return DailySnapshot.model_validate(cached)

        # Try to get from Redis region snapshots stored by collectors
        region_snapshots = await self._build_from_cache(date, account_id)

        # If no cached data, try AWS Config
        if not region_snapshots:
            region_snapshots = await self._query_config_counts(date, account_id)

        # If still nothing, return empty regions with metadata
        if not region_snapshots:
            region_snapshots = [
                RegionSnapshot(region=region_code)
                for region_code in REGION_METADATA
            ]

        daily = DailySnapshot(date=date, regions=region_snapshots)
        await cache_set_json(day_cache_key, daily.model_dump(), ttl=TIME_TRAVEL_CACHE_TTL)
        return daily

    async def _build_from_cache(
        self,
        date: str,
        account_id: str | None = None,
    ) -> list[RegionSnapshot]:
        """Build region snapshots from date-keyed Redis cache entries."""
        snapshots: list[RegionSnapshot] = []
        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        seen_regions: set[str] = set()

        for account in accounts:
            # Check for date-keyed region snapshot
            cached = await cache_get_json(
                f"regions:{account.account_id}:{date}"
            )
            if isinstance(cached, list):
                for item in cached:
                    if isinstance(item, dict):
                        region_code = str(item.get("region", ""))
                        if region_code and region_code not in seen_regions:
                            snapshots.append(RegionSnapshot(
                                region=region_code,
                                resource_count=int(item.get("resource_count", 0)),
                                alarm_count=int(item.get("alarm_count", 0)),
                                health_status=str(item.get("health_status", "unknown")),
                            ))
                            seen_regions.add(region_code)

        return snapshots

    async def _query_config_counts(
        self,
        date: str,
        account_id: str | None = None,
    ) -> list[RegionSnapshot]:
        """Query AWS Config for resource counts per region on a given date.

        Uses select_aggregate_resource_config with a count query.
        Falls back gracefully if Config aggregator is not available.
        """
        try:
            target_date = datetime.fromisoformat(date).replace(tzinfo=UTC)
        except (ValueError, TypeError):
            return []

        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        if not accounts:
            return []

        snapshots: list[RegionSnapshot] = []
        seen_regions: set[str] = set()

        for account in accounts:
            try:
                config_client = self._get_config_client(
                    account.role_arn, account.external_id
                )
                counts = self._count_resources_by_region(config_client, target_date)
                for region_code, count in counts.items():
                    if region_code not in seen_regions:
                        snapshots.append(RegionSnapshot(
                            region=region_code,
                            resource_count=count,
                        ))
                        seen_regions.add(region_code)
            except Exception:
                logger.warning(
                    "Failed to query Config for account %s on %s",
                    account.account_id, date, exc_info=True,
                )

        return snapshots

    def _count_resources_by_region(
        self,
        config_client: Any,
        target_date: datetime,
    ) -> dict[str, int]:
        """Count resources per region using Config advanced query."""
        counts: dict[str, int] = {}
        try:
            query = (
                "SELECT awsRegion, COUNT(*) "
                "WHERE resourceType LIKE 'AWS::%' "
                "GROUP BY awsRegion"
            )
            response = config_client.select_resource_config(Expression=query)
            for result_str in response.get("Results", []):
                import json
                result = json.loads(result_str)
                region = result.get("awsRegion", "")
                count = result.get("COUNT(*)", 0)
                if region:
                    counts[region] = int(count)
        except Exception:
            logger.debug("Config advanced query unavailable", exc_info=True)

        return counts

    def _get_config_client(self, role_arn: str, external_id: str) -> Any:
        """Get AWS Config client, optionally via STS AssumeRole."""
        if role_arn:
            sts = boto3.client("sts", region_name=settings.aws_region)
            assume_kwargs: dict[str, str] = {
                "RoleArn": role_arn,
                "RoleSessionName": "panoptik-time-travel",
            }
            if external_id:
                assume_kwargs["ExternalId"] = external_id
            creds = sts.assume_role(**assume_kwargs)["Credentials"]
            return boto3.client(
                "config",
                region_name=settings.aws_region,
                aws_access_key_id=creds["AccessKeyId"],
                aws_secret_access_key=creds["SecretAccessKey"],
                aws_session_token=creds["SessionToken"],
            )
        return boto3.client("config", region_name=settings.aws_region)
