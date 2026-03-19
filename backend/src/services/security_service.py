"""Security service: read security findings from cache."""

from __future__ import annotations

import logging
from typing import Any

from src.models.security import SecurityFinding, SecurityFindingsResponse, SecuritySummary
from src.services.account_service import get_enabled_accounts
from src.services.cache_service import cache_get_json
from src.utils.region_metadata import REGION_METADATA

logger = logging.getLogger(__name__)


class SecurityService:
    """Service for reading security findings from Redis cache."""

    async def get_findings(
        self,
        account_id: str | None = None,
        region: str | None = None,
        severity: str | None = None,
        source: str | None = None,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> SecurityFindingsResponse:
        """Get paginated security findings from cache."""
        all_findings: list[dict[str, Any]] = []

        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        regions = [region] if region else list(REGION_METADATA.keys())

        for acct in accounts:
            for r in regions:
                cached = await cache_get_json(
                    f"security:findings:{acct.account_id}:{r}"
                )
                if isinstance(cached, list):
                    all_findings.extend(
                        item for item in cached if isinstance(item, dict)
                    )

        # Apply filters
        if severity:
            all_findings = [
                f for f in all_findings if f.get("severity") == severity
            ]
        if source:
            all_findings = [
                f for f in all_findings if f.get("source") == source
            ]
        if status:
            all_findings = [
                f for f in all_findings if f.get("status") == status
            ]

        # Sort by severity priority
        severity_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFORMATIONAL": 4}
        all_findings.sort(
            key=lambda f: severity_order.get(str(f.get("severity", "")), 5)
        )

        total = len(all_findings)
        page_items = all_findings[offset : offset + limit]
        next_offset = offset + limit if offset + limit < total else None

        findings = [SecurityFinding.model_validate(f) for f in page_items]

        return SecurityFindingsResponse(
            findings=findings,
            total=total,
            next_offset=next_offset,
        )

    async def get_resource_findings(
        self,
        resource_arn: str,
        account_id: str | None = None,
    ) -> list[SecurityFinding]:
        """Get findings for a specific resource."""
        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        for acct in accounts:
            cached = await cache_get_json(
                f"security:resource:{acct.account_id}:{resource_arn}"
            )
            if isinstance(cached, list):
                return [
                    SecurityFinding.model_validate(f)
                    for f in cached
                    if isinstance(f, dict)
                ]
        return []

    async def get_security_summary(
        self,
        account_id: str | None = None,
    ) -> SecuritySummary:
        """Get aggregated security summary."""
        all_findings: list[dict[str, Any]] = []
        has_cached_data = False

        accounts = get_enabled_accounts()
        if account_id and account_id != "all":
            accounts = [a for a in accounts if a.account_id == account_id]

        for acct in accounts:
            for region in REGION_METADATA:
                cached = await cache_get_json(
                    f"security:findings:{acct.account_id}:{region}"
                )
                if isinstance(cached, list):
                    has_cached_data = True
                    all_findings.extend(
                        item for item in cached if isinstance(item, dict)
                    )

        by_severity: dict[str, int] = {}
        by_region: dict[str, int] = {}
        passed = 0
        total_with_compliance = 0

        for f in all_findings:
            sev = str(f.get("severity", "INFORMATIONAL"))
            by_severity[sev] = by_severity.get(sev, 0) + 1

            reg = str(f.get("region", ""))
            by_region[reg] = by_region.get(reg, 0) + 1

            cs = f.get("compliance_status")
            if cs:
                total_with_compliance += 1
                if cs == "PASSED":
                    passed += 1

        # Security Hub is enabled if we have cached data OR actual findings
        security_hub_enabled = has_cached_data or len(all_findings) > 0

        compliance_score = (
            (passed / total_with_compliance * 100)
            if total_with_compliance > 0
            else (0.0 if not security_hub_enabled else 100.0)
        )

        return SecuritySummary(
            total_findings=len(all_findings),
            by_severity=by_severity,
            by_region=by_region,
            compliance_score=round(compliance_score, 1),
            trend=[],
            security_hub_enabled=security_hub_enabled,
        )
