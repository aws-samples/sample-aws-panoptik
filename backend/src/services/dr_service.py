"""DR readiness service: scorecard retrieval and gap reporting from Redis cache."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from typing import Any

from src.models.dr import (
    DRGap,
    DRGapList,
    DRGrade,
    DRScorecard,
    ResourceDRStatus,
)
from src.services.account_service import get_enabled_accounts
from src.services.cache_service import cache_get_json

logger = logging.getLogger(__name__)


def grade_from_score(score: float) -> DRGrade:
    """Map a numeric score (0-100) to a letter grade."""
    if score >= 90:
        return DRGrade.A
    if score >= 80:
        return DRGrade.B
    if score >= 70:
        return DRGrade.C
    if score >= 60:
        return DRGrade.D
    return DRGrade.F


# DR criteria definitions per resource type
DR_CRITERIA: dict[str, list[dict[str, str]]] = {
    "AWS::RDS::DBInstance": [
        {
            "key": "multi_az",
            "label": "Multi-AZ",
            "recommendation": "Enable Multi-AZ for automatic failover",
        },
        {
            "key": "backup_enabled",
            "label": "Automated Backups",
            "recommendation": "Enable automated backups with retention",
        },
        {
            "key": "replication_enabled",
            "label": "Read Replica",
            "recommendation": "Create a cross-region read replica for DR",
        },
    ],
    "AWS::S3::Bucket": [
        {
            "key": "backup_enabled",
            "label": "Versioning",
            "recommendation": "Enable versioning for deletion protection",
        },
        {
            "key": "replication_enabled",
            "label": "Cross-Region Replication",
            "recommendation": "Enable cross-region replication for DR",
        },
    ],
    "AWS::DynamoDB::Table": [
        {
            "key": "backup_enabled",
            "label": "Point-in-Time Recovery",
            "recommendation": "Enable PITR for continuous backups",
        },
        {
            "key": "replication_enabled",
            "label": "Global Tables",
            "recommendation": "Configure global tables for replication",
        },
    ],
    "AWS::ECS::Service": [
        {
            "key": "multi_az",
            "label": "Multi-AZ Deployment",
            "recommendation": "Deploy tasks across multiple AZs",
        },
        {
            "key": "backup_enabled",
            "label": "Desired Count >= 2",
            "recommendation": "Set desired count >= 2 for redundancy",
        },
    ],
}


class DRService:
    """Service for DR readiness scorecard and gap management."""

    async def get_scorecard(self, account_id: str | None = None) -> DRScorecard:
        """Get DR scorecard from cache."""
        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        for account in accounts:
            aid = account.account_id
            cached = await cache_get_json(f"dr:scorecard:{aid}")
            if isinstance(cached, dict):
                return DRScorecard.model_validate(cached)

        return DRScorecard(as_of=datetime.now(tz=UTC).isoformat())

    async def get_gaps(
        self,
        account_id: str | None = None,
        min_grade: str | None = None,
    ) -> DRGapList:
        """Get DR gaps from cache, optionally filtered by minimum grade."""
        all_gaps: list[dict[str, Any]] = []

        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        for account in accounts:
            aid = account.account_id
            cached = await cache_get_json(f"dr:gaps:{aid}")
            if isinstance(cached, list):
                for item in cached:
                    if isinstance(item, dict):
                        all_gaps.append(item)

        # Filter by min_grade (only show gaps at or below this grade)
        if min_grade:
            grade_order = {"A": 0, "B": 1, "C": 2, "D": 3, "F": 4}
            min_level = grade_order.get(min_grade.upper(), 4)
            all_gaps = [
                g for g in all_gaps
                if grade_order.get(str(g.get("grade", "F")), 4) >= min_level
            ]

        gaps = [DRGap(**g) for g in all_gaps]
        return DRGapList(gaps=gaps, total=len(gaps))

    async def get_resource_status(
        self,
        resource_id: str,
        account_id: str | None = None,
    ) -> ResourceDRStatus:
        """Get DR status for a specific resource from cache."""
        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        for account in accounts:
            aid = account.account_id
            cache_key = f"dr:resource:{aid}:{resource_id}"
            cached = await cache_get_json(cache_key)
            if isinstance(cached, dict):
                return ResourceDRStatus.model_validate(cached)

        return ResourceDRStatus(resource_id=resource_id)
