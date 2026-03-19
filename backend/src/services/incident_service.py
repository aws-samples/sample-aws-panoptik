"""Incident CRUD, status transitions, and signal correlation."""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from src.config import settings
from src.models.incident import (
    Incident,
    IncidentEvent,
    IncidentSeverity,
    IncidentStatus,
)
from src.services.cache_service import (
    cache_get_json,
    cache_set,
    cache_set_json,
    cache_zadd,
    cache_zrangebyscore,
    cache_zrem,
)

logger = logging.getLogger(__name__)

INCIDENTS_INDEX_KEY = "incidents:index"


def _incident_key(incident_id: str) -> str:
    return f"incident:{incident_id}"


def _alarm_mapping_key(alarm_arn: str) -> str:
    """D2: O(1) dedup lookup for alarm ARN -> incident ID."""
    return f"incident:alarm:{alarm_arn}"


async def create_incident(
    title: str,
    severity: IncidentSeverity,
    events: list[IncidentEvent],
    affected_resources: list[str],
    account_id: str,
    regions: list[str],
    correlated_alarm_arns: list[str],
) -> Incident:
    """Create a new incident and store in Redis."""
    now = datetime.now(UTC)
    incident = Incident(
        id=str(uuid.uuid4()),
        title=title,
        severity=severity,
        status=IncidentStatus.DETECTED,
        created_at=now,
        updated_at=now,
        affected_resources=affected_resources,
        timeline=events,
        account_id=account_id,
        regions=regions,
        correlated_alarm_arns=correlated_alarm_arns,
    )

    ttl = settings.incident_ttl
    await cache_set_json(_incident_key(incident.id), incident.model_dump(), ttl=ttl)

    # D1: Add to sorted set index with created_at timestamp as score
    await cache_zadd(INCIDENTS_INDEX_KEY, {incident.id: now.timestamp()})

    # D2: Store alarm ARN -> incident ID mappings
    for arn in correlated_alarm_arns:
        await cache_set(_alarm_mapping_key(arn), incident.id, ttl=ttl)

    logger.info("Created incident %s: %s (severity=%s)", incident.id, title, severity.value)
    return incident


async def get_incident(incident_id: str) -> Incident | None:
    """Retrieve a single incident from Redis."""
    data = await cache_get_json(_incident_key(incident_id))
    if not isinstance(data, dict):
        return None
    try:
        return Incident.model_validate(data)
    except Exception:
        logger.warning("Failed to parse incident %s", incident_id, exc_info=True)
        return None


async def list_incidents(
    status_filter: IncidentStatus | None = None,
    severity_filter: IncidentSeverity | None = None,
) -> list[Incident]:
    """List incidents from the sorted set index (D1)."""
    incident_ids = await cache_zrangebyscore(INCIDENTS_INDEX_KEY)
    incidents: list[Incident] = []

    for iid in incident_ids:
        incident = await get_incident(iid)
        if incident is None:
            # Stale index entry — clean up
            await cache_zrem(INCIDENTS_INDEX_KEY, iid)
            continue
        if status_filter and incident.status != status_filter:
            continue
        if severity_filter and incident.severity != severity_filter:
            continue
        incidents.append(incident)

    # Most recent first
    incidents.sort(key=lambda i: i.created_at, reverse=True)
    return incidents


async def update_status(incident_id: str, new_status: IncidentStatus) -> Incident | None:
    """Validate and apply status transition (D5)."""
    incident = await get_incident(incident_id)
    if incident is None:
        return None

    if not incident.status.can_transition_to(new_status):
        raise ValueError(
            f"Invalid transition: {incident.status.value} -> {new_status.value}"
        )

    now = datetime.now(UTC)
    incident.status = new_status
    incident.updated_at = now

    if new_status == IncidentStatus.RESOLVED:
        incident.resolved_at = now

    # Add status change event to timeline
    event = IncidentEvent(
        id=str(uuid.uuid4()),
        timestamp=now,
        event_type="status_change",
        source="user",
        description=f"Status changed to {new_status.value}",
    )
    incident.timeline.append(event)

    # Refresh TTL on status update
    ttl = settings.incident_ttl
    if new_status == IncidentStatus.RESOLVED:
        ttl = min(ttl, 3600)  # Resolved incidents get shorter TTL (1h)

    await cache_set_json(_incident_key(incident.id), incident.model_dump(), ttl=ttl)
    return incident


async def get_incident_id_for_alarm(alarm_arn: str) -> str | None:
    """D2: O(1) check if an alarm is already part of an incident."""
    from src.services.cache_service import cache_get

    return await cache_get(_alarm_mapping_key(alarm_arn))


def correlate_signals(
    alarms: list[dict[str, object]], account_id: str,
) -> list[list[dict[str, object]]]:
    """Group alarms by time window and region proximity.

    Returns groups of 2+ correlated alarms.
    """
    if len(alarms) < 2:
        return []

    # Sort by alarm name (proxy for state-change time since we don't have timestamp in cache)
    # Group alarms that are in ALARM state within same account
    alarm_state = [a for a in alarms if str(a.get("state", "")).upper() == "ALARM"]

    if len(alarm_state) < 2:
        return []

    # Group by region
    by_region: dict[str, list[dict[str, object]]] = {}
    for alarm in alarm_state:
        region = str(alarm.get("region", "unknown"))
        by_region.setdefault(region, []).append(alarm)

    # Return groups of 2+ alarms in same region
    groups: list[list[dict[str, object]]] = []
    for region_alarms in by_region.values():
        if len(region_alarms) >= 2:
            groups.append(region_alarms)

    return groups


def determine_severity(alarms: list[dict[str, object]]) -> IncidentSeverity:
    """Determine incident severity from correlated alarms."""
    count = len(alarms)
    severities = {str(a.get("severity", "")).lower() for a in alarms}

    if "critical" in severities or count >= 5:
        return IncidentSeverity.CRITICAL
    if count >= 3:
        return IncidentSeverity.HIGH
    return IncidentSeverity.MEDIUM
