"""Incident collector: scan cached alarms, detect correlated anomalies, auto-create incidents.

D4: This is a plain class, NOT extending BaseCollector. It reads Redis cache, not AWS APIs.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from src.models.incident import IncidentEvent
from src.services.account_service import get_enabled_accounts
from src.services.cache_service import cache_get_json
from src.services.incident_service import (
    correlate_signals,
    create_incident,
    determine_severity,
    get_incident_id_for_alarm,
)
from src.utils.region_metadata import get_all_region_codes

logger = logging.getLogger(__name__)


class IncidentCollector:
    """Scan cached alarms and auto-create incidents for correlated anomalies."""

    async def run(self) -> None:
        """Run incident detection across all accounts."""
        accounts = self._get_accounts()
        if not accounts:
            logger.warning("No enabled accounts for incident collection")
            return

        for account in accounts:
            account_id = account["account_id"]
            try:
                await self._process_account(account_id)
            except Exception:
                logger.error(
                    "Incident collection failed for account %s",
                    account_id,
                    exc_info=True,
                )

    async def _process_account(self, account_id: str) -> None:
        """Scan alarms for a single account and create incidents."""
        regions = get_all_region_codes()
        all_alarms: list[dict[str, object]] = []

        for region in regions:
            cached = await cache_get_json(f"alarms:{account_id}:{region}")
            if isinstance(cached, list):
                all_alarms.extend(cached)  # type: ignore[arg-type]

        if not all_alarms:
            return

        # Correlate signals
        groups = correlate_signals(all_alarms, account_id)

        for group in groups:
            await self._create_incident_for_group(group, account_id)

    async def _create_incident_for_group(
        self, alarms: list[dict[str, object]], account_id: str,
    ) -> None:
        """Create an incident for a group of correlated alarms, with dedup."""
        alarm_arns: list[str] = []
        for a in alarms:
            arn = str(a.get("alarm_arn", ""))
            if not arn:
                continue
            alarm_arns.append(arn)

        # D2: Dedup — skip if any alarm is already in an active incident
        for arn in alarm_arns:
            existing = await get_incident_id_for_alarm(arn)
            if existing:
                logger.debug("Alarm %s already in incident %s, skipping group", arn, existing)
                return

        # Build timeline events from alarms
        now = datetime.now(UTC)
        events: list[IncidentEvent] = []
        affected_resources: list[str] = []
        regions: set[str] = set()

        for alarm in alarms:
            resource_id = str(alarm.get("resource_id", ""))
            if resource_id and resource_id not in affected_resources:
                affected_resources.append(resource_id)
            region = str(alarm.get("region", ""))
            if region:
                regions.add(region)

            events.append(
                IncidentEvent(
                    id=str(uuid.uuid4()),
                    timestamp=now,
                    event_type="alarm",
                    source=str(alarm.get("namespace", "CloudWatch")),
                    description=(
                        f"Alarm {alarm.get('alarm_name', 'unknown')} "
                        f"in {alarm.get('state', 'ALARM')} state"
                    ),
                    resource_id=resource_id,
                    raw_data=dict(alarm),
                )
            )

        severity = determine_severity(alarms)
        alarm_names = [str(a.get("alarm_name", "")) for a in alarms[:3]]
        title = f"Correlated alarms: {', '.join(alarm_names)}"
        if len(alarms) > 3:
            title += f" (+{len(alarms) - 3} more)"

        await create_incident(
            title=title,
            severity=severity,
            events=events,
            affected_resources=affected_resources,
            account_id=account_id,
            regions=sorted(regions),
            correlated_alarm_arns=alarm_arns,
        )

    @staticmethod
    def _get_accounts() -> list[dict[str, str]]:
        """Get enabled accounts."""
        return [
            {
                "account_id": a.account_id,
                "role_arn": a.role_arn,
                "external_id": a.external_id,
            }
            for a in get_enabled_accounts()
        ]
