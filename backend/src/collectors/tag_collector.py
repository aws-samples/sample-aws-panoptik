"""Tag collector: Resource Groups Tagging API background worker."""

from __future__ import annotations

import logging
from typing import Any

from src.collectors.base_collector import BaseCollector
from src.config import settings
from src.services.cache_service import cache_set_json

logger = logging.getLogger(__name__)

TAG_CACHE_TTL = 3900  # 65 min (must exceed 60-min collection interval)


class TagCollector(BaseCollector):
    """Collect tag compliance data from Resource Groups Tagging API."""

    async def run(self) -> None:
        """Run tag collection across all accounts."""
        accounts = self.get_accounts()
        if not accounts:
            logger.warning("No enabled accounts for tag collection")
            return

        required_tags = [
            t.strip() for t in settings.required_tags.split(",") if t.strip()
        ]
        if not required_tags:
            logger.info("No required tags configured, skipping tag collection")
            return

        for account in accounts:
            account_id = account["account_id"]
            role_arn = account["role_arn"]
            external_id = account["external_id"]

            logger.info("Starting tag collection for account %s", account_id)
            try:
                await self._collect_for_account(
                    account_id, role_arn, external_id, required_tags
                )
            except Exception:
                logger.error(
                    "Tag collection failed for account %s",
                    account_id,
                    exc_info=True,
                )

    async def _collect_for_account(
        self,
        account_id: str,
        role_arn: str,
        external_id: str,
        required_tags: list[str],
    ) -> None:
        """Collect tag compliance for an account across regions."""
        regions = self.get_regions()
        all_resources: list[dict[str, Any]] = []
        compliant_count = 0
        non_compliant: list[dict[str, Any]] = []
        missing_counts: dict[str, int] = {tag: 0 for tag in required_tags}

        for region in regions:
            try:
                client = await self.get_client_for_region(
                    "resourcegroupstaggingapi",
                    account_id,
                    region,
                    role_arn,
                    external_id,
                )
                if client is None:
                    continue

                resources = await self.paginate_sync_call(
                    client,
                    "get_resources",
                    result_key="ResourceTagMappingList",
                    token_key="PaginationToken",
                    token_param="PaginationToken",
                )

                for res in resources:
                    arn = res.get("ResourceARN", "")
                    tags_list = res.get("Tags", [])
                    existing_tags = {
                        t.get("Key", ""): t.get("Value", "") for t in tags_list
                    }
                    existing_keys = set(existing_tags.keys())
                    missing = [t for t in required_tags if t not in existing_keys]

                    all_resources.append(res)
                    if missing:
                        for tag in missing:
                            missing_counts[tag] = missing_counts.get(tag, 0) + 1
                        # Determine resource type from ARN
                        parts = arn.split(":")
                        resource_type = parts[2] if len(parts) > 2 else "unknown"
                        non_compliant.append({
                            "resource_arn": arn,
                            "resource_type": resource_type,
                            "region": region,
                            "existing_tags": existing_tags,
                            "missing_tags": missing,
                        })
                    else:
                        compliant_count += 1

            except Exception as e:
                error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
                if error_code in ("AccessDeniedException", "AuthFailure"):
                    logger.debug(
                        "Tagging API not accessible in %s for %s", region, account_id
                    )
                else:
                    logger.warning(
                        "Tag collection failed in %s: %s", region, e
                    )

        total = len(all_resources)
        compliance_pct = (compliant_count / total * 100) if total > 0 else 100.0

        await cache_set_json(
            f"tags:compliance:{account_id}",
            {
                "total_resources": total,
                "compliant_resources": compliant_count,
                "compliance_percentage": round(compliance_pct, 2),
                "missing_tags": missing_counts,
            },
            ttl=TAG_CACHE_TTL,
        )

        await cache_set_json(
            f"tags:non-compliant:{account_id}",
            non_compliant,
            ttl=TAG_CACHE_TTL,
        )

        logger.info(
            "Tag collection complete for account %s: %d/%d compliant (%.1f%%)",
            account_id,
            compliant_count,
            total,
            compliance_pct,
        )
