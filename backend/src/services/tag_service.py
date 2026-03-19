"""Tag compliance service: read tag data from cache."""

from __future__ import annotations

import logging
from typing import Any

from src.models.tags import (
    NonCompliantResource,
    NonCompliantResourcesResponse,
    TagComplianceSummary,
)
from src.services.account_service import get_enabled_accounts
from src.services.cache_service import cache_get_json

logger = logging.getLogger(__name__)


class TagService:
    """Service for reading tag compliance data from Redis cache."""

    async def get_tag_compliance(
        self,
        account_id: str | None = None,
    ) -> TagComplianceSummary:
        """Get tag compliance summary from cache."""
        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        total_resources = 0
        compliant_resources = 0
        all_missing: dict[str, int] = {}

        for acct in accounts:
            cached = await cache_get_json(f"tags:compliance:{acct.account_id}")
            if isinstance(cached, dict):
                total_resources += int(str(cached.get("total_resources", 0)))
                compliant_resources += int(str(cached.get("compliant_resources", 0)))
                missing = cached.get("missing_tags", {})
                if isinstance(missing, dict):
                    for tag, count in missing.items():
                        all_missing[str(tag)] = all_missing.get(str(tag), 0) + int(count)

        compliance_pct = (
            (compliant_resources / total_resources * 100)
            if total_resources > 0
            else 100.0
        )

        return TagComplianceSummary(
            total_resources=total_resources,
            compliant_resources=compliant_resources,
            compliance_percentage=round(compliance_pct, 2),
            missing_tags=all_missing,
        )

    async def get_non_compliant_resources(
        self,
        account_id: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> NonCompliantResourcesResponse:
        """Get paginated non-compliant resources from cache."""
        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        all_non_compliant: list[dict[str, Any]] = []
        for acct in accounts:
            cached = await cache_get_json(f"tags:non-compliant:{acct.account_id}")
            if isinstance(cached, list):
                all_non_compliant.extend(
                    item for item in cached if isinstance(item, dict)
                )

        total = len(all_non_compliant)
        page_items = all_non_compliant[offset : offset + limit]
        next_offset = offset + limit if offset + limit < total else None

        resources = [NonCompliantResource.model_validate(r) for r in page_items]

        return NonCompliantResourcesResponse(
            resources=resources,
            total=total,
            next_offset=next_offset,
        )
