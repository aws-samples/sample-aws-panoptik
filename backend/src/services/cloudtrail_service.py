"""CloudTrail service: LookupEvents by resource with Redis caching."""

from __future__ import annotations

import asyncio
import json
import logging
from datetime import UTC, datetime, timedelta
from typing import Any

from botocore.exceptions import ClientError

from src.config import settings
from src.models.activity import ActivityEvent, ActivityResponse
from src.services.cache_service import cache_get_json, cache_set_json
from src.utils.aws_client import get_client

logger = logging.getLogger(__name__)


class CloudTrailService:
    """Service for fetching CloudTrail activity events."""

    async def get_resource_activity(
        self,
        resource_id: str,
        resource_name: str,
        region: str,
        account_id: str,
        role_arn: str,
        external_id: str,
        days: int = 7,
        resource_arn: str = "",
    ) -> ActivityResponse:
        """Get CloudTrail events for a resource with caching."""
        days = max(1, min(days, 90))
        cache_key = f"aws:activity:{resource_id}:{days}"

        # Check cache first
        cached = await cache_get_json(cache_key)
        if isinstance(cached, dict):
            return ActivityResponse.model_validate(cached)

        try:
            client = await get_client(
                "cloudtrail", account_id, region, role_arn, external_id
            )

            end_time = datetime.now(tz=UTC)
            start_time = end_time - timedelta(days=days)

            # CloudTrail indexes by resource name — try ARN first (most
            # specific), then resource name, then resource_id as fallback.
            lookup_candidates: list[str] = []
            if resource_arn:
                lookup_candidates.append(resource_arn)
            if resource_name and resource_name not in lookup_candidates:
                lookup_candidates.append(resource_name)
            if resource_id and resource_id not in lookup_candidates:
                lookup_candidates.append(resource_id)

            if not lookup_candidates:
                return ActivityResponse(resource_id=resource_id)

            all_events: list[dict[str, Any]] = []
            seen_event_ids: set[str] = set()

            for lookup_name in lookup_candidates:
                response = await asyncio.to_thread(
                    client.lookup_events,
                    LookupAttributes=[
                        {
                            "AttributeKey": "ResourceName",
                            "AttributeValue": lookup_name,
                        }
                    ],
                    StartTime=start_time,
                    EndTime=end_time,
                    MaxResults=50,
                )
                for evt in response.get("Events", []):
                    event_id = evt.get("EventId", "")
                    if event_id not in seen_event_ids:
                        seen_event_ids.add(event_id)
                        all_events.append(evt)
                # Stop early if we already have results
                if all_events:
                    break

            events = [self._parse_event(evt) for evt in all_events]

            now_iso = datetime.now(tz=UTC).isoformat()
            activity_response = ActivityResponse(
                resource_id=resource_id,
                events=events,
                cached_at=now_iso,
            )

            # Cache for 15 minutes (CloudTrail has 2 TPS limit)
            await cache_set_json(
                cache_key,
                activity_response.model_dump(),
                ttl=settings.cloudtrail_cache_ttl,
            )

            return activity_response

        except ClientError as e:
            error_code = e.response.get("Error", {}).get("Code", "")
            if error_code == "ThrottlingException":
                logger.warning(
                    "CloudTrail throttled for %s, serving stale cache if available",
                    resource_id,
                )
                # Try to serve stale cache
                stale = await cache_get_json(cache_key)
                if isinstance(stale, dict):
                    return ActivityResponse.model_validate(stale)
            logger.error(
                "CloudTrail error for %s: %s", resource_id, e, exc_info=True
            )
            return ActivityResponse(resource_id=resource_id)

        except Exception:
            logger.error(
                "Failed to fetch activity for %s in %s",
                resource_id,
                region,
                exc_info=True,
            )
            # Serve stale on any error
            stale = await cache_get_json(cache_key)
            if isinstance(stale, dict):
                return ActivityResponse.model_validate(stale)
            return ActivityResponse(resource_id=resource_id)

    def _parse_event(self, event: dict[str, Any]) -> ActivityEvent:
        """Parse a CloudTrail event into our model."""
        event_time = event.get("EventTime")
        if event_time is not None and hasattr(event_time, "isoformat"):
            event_time_str: str = event_time.isoformat()
        else:
            event_time_str = str(event_time) if event_time else ""

        username = event.get("Username", "")

        # Extract additional fields from CloudTrailEvent JSON
        cloud_trail_event: dict[str, Any] = {}
        raw_event = event.get("CloudTrailEvent", "")
        if isinstance(raw_event, str) and raw_event:
            import contextlib

            with contextlib.suppress(json.JSONDecodeError, TypeError):
                cloud_trail_event = json.loads(raw_event)

        return ActivityEvent(
            event_name=event.get("EventName", ""),
            event_time=event_time_str,
            username=username,
            source_ip=cloud_trail_event.get("sourceIPAddress", ""),
            event_source=event.get("EventSource", ""),
            read_only=cloud_trail_event.get("readOnly", True),
            error_code=cloud_trail_event.get("errorCode"),
            error_message=cloud_trail_event.get("errorMessage"),
        )
