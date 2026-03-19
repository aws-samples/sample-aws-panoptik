"""History service: AWS Config history retrieval and diff computation."""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any

import boto3

from src.config import settings
from src.models.history import ConfigDiff, DiffResponse, HistoryResponse, ResourceSnapshot
from src.services.cache_service import cache_get_json, cache_set_json

logger = logging.getLogger(__name__)

HISTORY_CACHE_TTL = 900  # 15 minutes


class HistoryService:
    """Service for resource configuration history via AWS Config."""

    async def get_resource_history(
        self,
        resource_id: str,
        resource_type: str,
        start_date: str,
        end_date: str,
        account_id: str = "",
        role_arn: str = "",
        external_id: str = "",
    ) -> HistoryResponse:
        """Get resource config history from AWS Config.

        Paginates GetResourceConfigHistory per N1.
        """
        cache_key = f"aws:history:{resource_id}:{start_date}:{end_date}"
        cached = await cache_get_json(cache_key)
        if isinstance(cached, dict) and "snapshots" in cached:
            raw_snapshots = cached["snapshots"]
            if isinstance(raw_snapshots, list):
                snapshots = [
                    ResourceSnapshot(**s) for s in raw_snapshots if isinstance(s, dict)
                ]
                return HistoryResponse(snapshots=snapshots)

        try:
            config_client = self._get_config_client(role_arn, external_id)
            snapshots = await self._fetch_history(
                config_client, resource_id, resource_type, start_date, end_date
            )
            # Cache the result
            await cache_set_json(
                cache_key,
                {"snapshots": [s.model_dump() for s in snapshots]},
                ttl=HISTORY_CACHE_TTL,
            )
            return HistoryResponse(snapshots=snapshots)
        except Exception:
            logger.warning("Failed to fetch config history for %s", resource_id, exc_info=True)
            return HistoryResponse(snapshots=[])

    async def _fetch_history(
        self,
        config_client: Any,
        resource_id: str,
        resource_type: str,
        start_date: str,
        end_date: str,
    ) -> list[ResourceSnapshot]:
        """Fetch paginated history from AWS Config."""
        snapshots: list[ResourceSnapshot] = []
        kwargs: dict[str, Any] = {
            "resourceType": resource_type,
            "resourceId": resource_id,
            "laterTime": datetime.fromisoformat(end_date).replace(tzinfo=UTC),
            "earlierTime": datetime.fromisoformat(start_date).replace(tzinfo=UTC),
            "limit": 100,
        }

        # Paginate (N1)
        while True:
            response = config_client.get_resource_config_history(**kwargs)
            for item in response.get("configurationItems", []):
                config_str = item.get("configuration", "{}")
                try:
                    config_dict = (
                        json.loads(config_str) if isinstance(config_str, str) else config_str
                    )
                except (json.JSONDecodeError, TypeError):
                    config_dict = {}
                snapshots.append(ResourceSnapshot(
                    timestamp=str(item.get("configurationItemCaptureTime", "")),
                    configuration=config_dict if isinstance(config_dict, dict) else {},
                    resource_type=str(item.get("resourceType", "")),
                    resource_id=str(item.get("resourceId", "")),
                ))

            next_token = response.get("nextToken")
            if not next_token:
                break
            kwargs["nextToken"] = next_token

        return snapshots

    def diff_snapshots(
        self, snapshot_a: ResourceSnapshot, snapshot_b: ResourceSnapshot
    ) -> DiffResponse:
        """Compute diff between two configuration snapshots."""
        diffs = _deep_diff(snapshot_a.configuration, snapshot_b.configuration)
        return DiffResponse(
            diffs=diffs,
            timestamp_a=snapshot_a.timestamp,
            timestamp_b=snapshot_b.timestamp,
        )

    def _get_config_client(self, role_arn: str, external_id: str) -> Any:
        """Get AWS Config client, optionally via STS AssumeRole."""
        if role_arn:
            sts = boto3.client("sts", region_name=settings.aws_region)
            assume_kwargs: dict[str, str] = {
                "RoleArn": role_arn,
                "RoleSessionName": "panoptik-history",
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


_MAX_DIFF_DEPTH = 10


def _deep_diff(
    before: dict[str, Any], after: dict[str, Any], prefix: str = "",
    _depth: int = 0,
) -> list[ConfigDiff]:
    """Deep diff two configuration dicts."""
    if _depth >= _MAX_DIFF_DEPTH:
        if before != after:
            return [ConfigDiff(field=prefix or "(root)", before=before, after=after)]
        return []

    diffs: list[ConfigDiff] = []
    all_keys = set(before.keys()) | set(after.keys())

    for key in sorted(all_keys):
        field = f"{prefix}.{key}" if prefix else key
        val_a = before.get(key)
        val_b = after.get(key)

        if key not in before:
            diffs.append(ConfigDiff(field=field, before=None, after=val_b))
        elif key not in after:
            diffs.append(ConfigDiff(field=field, before=val_a, after=None))
        elif isinstance(val_a, dict) and isinstance(val_b, dict):
            diffs.extend(_deep_diff(val_a, val_b, prefix=field, _depth=_depth + 1))
        elif val_a != val_b:
            diffs.append(ConfigDiff(field=field, before=val_a, after=val_b))

    return diffs
