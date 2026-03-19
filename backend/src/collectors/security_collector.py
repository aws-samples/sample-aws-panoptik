"""Security collector: Security Hub + GuardDuty background worker."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from src.collectors.base_collector import BaseCollector
from src.models.security import SecurityFinding
from src.services.cache_service import cache_set_json

logger = logging.getLogger(__name__)

SECURITY_CACHE_TTL = 3900  # 65 minutes (must exceed 60-min collection interval)


def _parse_securityhub_finding(raw: dict[str, Any]) -> SecurityFinding:
    """Parse a Security Hub finding into a SecurityFinding model."""
    severity_label = (
        raw.get("Severity", {}).get("Label", "INFORMATIONAL").upper()
    )
    if severity_label not in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"):
        severity_label = "INFORMATIONAL"

    resources = raw.get("Resources", [])
    resource_arn = resources[0].get("Id", "") if resources else None
    resource_type = resources[0].get("Type", "") if resources else None

    compliance = raw.get("Compliance", {})
    compliance_status = compliance.get("Status") if compliance else None

    recommendation = raw.get("Remediation", {}).get("Recommendation", {}).get("Text")

    return SecurityFinding(
        finding_id=raw.get("Id", ""),
        source="SecurityHub",
        title=raw.get("Title", ""),
        description=raw.get("Description", ""),
        severity=severity_label,
        status=raw.get("Workflow", {}).get("Status", "NEW"),
        resource_arn=resource_arn,
        resource_type=resource_type,
        region=raw.get("Region", ""),
        account_id=raw.get("AwsAccountId", ""),
        created_at=raw.get("CreatedAt", ""),
        updated_at=raw.get("UpdatedAt", ""),
        compliance_status=compliance_status,
        recommendation=recommendation,
    )


def _parse_guardduty_finding(
    raw: dict[str, Any], region: str, account_id: str
) -> SecurityFinding:
    """Parse a GuardDuty finding into a SecurityFinding model."""
    severity_val = raw.get("Severity", 0)
    if severity_val >= 8:
        severity = "CRITICAL"
    elif severity_val >= 7:
        severity = "HIGH"
    elif severity_val >= 4:
        severity = "MEDIUM"
    elif severity_val >= 1:
        severity = "LOW"
    else:
        severity = "INFORMATIONAL"

    resource_info = raw.get("Resource", {})
    resource_type = resource_info.get("ResourceType", "")
    # Try to get ARN from instance details or access key details
    instance_details = resource_info.get("InstanceDetails", {})
    resource_arn = instance_details.get("Arn")

    return SecurityFinding(
        finding_id=raw.get("Id", ""),
        source="GuardDuty",
        title=raw.get("Title", ""),
        description=raw.get("Description", ""),
        severity=severity,
        status="NEW",
        resource_arn=resource_arn,
        resource_type=resource_type,
        region=region,
        account_id=account_id,
        created_at=raw.get("CreatedAt", ""),
        updated_at=raw.get("UpdatedAt", ""),
        compliance_status=None,
        recommendation=None,
    )


class SecurityCollector(BaseCollector):
    """Collect security findings from Security Hub and GuardDuty."""

    async def run(self) -> None:
        """Run security collection across all accounts and regions."""
        accounts = self.get_accounts()
        if not accounts:
            logger.warning("No enabled accounts for security collection")
            return

        for account in accounts:
            account_id = account["account_id"]
            role_arn = account["role_arn"]
            external_id = account["external_id"]

            logger.info("Starting security collection for account %s", account_id)
            try:
                await self._collect_for_account(account_id, role_arn, external_id)
            except Exception:
                logger.error(
                    "Security collection failed for account %s",
                    account_id,
                    exc_info=True,
                )

    async def _collect_for_account(
        self, account_id: str, role_arn: str, external_id: str
    ) -> None:
        """Collect Security Hub and GuardDuty findings for an account."""
        regions = self.get_regions()
        total = 0

        for region in regions:
            sh_findings = await self._collect_securityhub(
                account_id, region, role_arn, external_id
            )
            gd_findings = await self._collect_guardduty(
                account_id, region, role_arn, external_id
            )

            # None means service unavailable; [] means success with 0 findings.
            # Only cache when at least one service returned a real result.
            all_findings: list[SecurityFinding] = (sh_findings or []) + (gd_findings or [])
            if sh_findings is not None or gd_findings is not None:
                finding_dicts = [f.model_dump() for f in all_findings]
                await cache_set_json(
                    f"security:findings:{account_id}:{region}",
                    finding_dicts,
                    ttl=SECURITY_CACHE_TTL,
                )

            if all_findings:
                # Per-resource cache
                resource_findings: dict[str, list[dict[str, Any]]] = {}
                for f in all_findings:
                    if f.resource_arn:
                        resource_findings.setdefault(f.resource_arn, []).append(
                            f.model_dump()
                        )
                for arn, findings in resource_findings.items():
                    await cache_set_json(
                        f"security:resource:{account_id}:{arn}",
                        findings,
                        ttl=SECURITY_CACHE_TTL,
                    )

                total += len(all_findings)

        logger.info(
            "Security collection complete for account %s: %d findings",
            account_id,
            total,
        )

    async def _collect_securityhub(
        self,
        account_id: str,
        region: str,
        role_arn: str,
        external_id: str,
    ) -> list[SecurityFinding] | None:
        """Collect findings from Security Hub for a region.

        Returns None when the service is unavailable (access denied, not enabled),
        or a list (possibly empty) on success.
        """
        try:
            client = await self.get_client_for_region(
                "securityhub", account_id, region, role_arn, external_id
            )
            if client is None:
                return None

            findings: list[SecurityFinding] = []
            next_token = None
            max_pages = 50

            for _page in range(max_pages):
                kwargs: dict[str, Any] = {
                    "Filters": {
                        "RecordState": [{"Value": "ACTIVE", "Comparison": "EQUALS"}],
                    },
                    "MaxResults": 100,
                }
                if next_token:
                    kwargs["NextToken"] = next_token

                response = await asyncio.to_thread(client.get_findings, **kwargs)

                for raw in response.get("Findings", []):
                    try:
                        findings.append(_parse_securityhub_finding(raw))
                    except Exception:
                        logger.warning(
                            "Failed to parse Security Hub finding in %s", region, exc_info=True
                        )

                next_token = response.get("NextToken")
                if not next_token:
                    break

                if len(findings) >= 5000:
                    logger.warning(
                        "Security Hub findings limit reached (%d) in %s, stopping pagination",
                        len(findings), region,
                    )
                    break

            return findings

        except Exception as e:
            error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
            if error_code in (
                "AccessDeniedException",
                "InvalidAccessException",
                "ResourceNotFoundException",
                "UnrecognizedClientException",
            ):
                logger.debug(
                    "Security Hub not available in %s for account %s: %s",
                    region,
                    account_id,
                    error_code,
                )
            else:
                logger.warning(
                    "Security Hub collection failed in %s: %s", region, e
                )
            return None

    async def _collect_guardduty(
        self,
        account_id: str,
        region: str,
        role_arn: str,
        external_id: str,
    ) -> list[SecurityFinding] | None:
        """Collect findings from GuardDuty for a region.

        Returns None when the service is unavailable (access denied, not enabled),
        or a list (possibly empty) on success.
        """
        try:
            client = await self.get_client_for_region(
                "guardduty", account_id, region, role_arn, external_id
            )
            if client is None:
                return None

            # Get detector ID first
            detectors_response = await asyncio.to_thread(client.list_detectors)
            detector_ids = detectors_response.get("DetectorIds", [])
            if not detector_ids:
                return []

            detector_id = detector_ids[0]

            # List finding IDs
            list_response = await asyncio.to_thread(
                client.list_findings,
                DetectorId=detector_id,
                FindingCriteria={
                    "Criterion": {
                        "service.archived": {"Eq": ["false"]},
                    }
                },
                MaxResults=50,
            )
            finding_ids = list_response.get("FindingIds", [])
            if not finding_ids:
                return []

            # Get finding details
            details_response = await asyncio.to_thread(
                client.get_findings,
                DetectorId=detector_id,
                FindingIds=finding_ids,
            )

            findings: list[SecurityFinding] = []
            for raw in details_response.get("Findings", []):
                try:
                    findings.append(
                        _parse_guardduty_finding(raw, region, account_id)
                    )
                except Exception:
                    logger.warning(
                        "Failed to parse GuardDuty finding in %s", region, exc_info=True
                    )
            return findings

        except Exception as e:
            error_code = getattr(e, "response", {}).get("Error", {}).get("Code", "")
            if error_code in (
                "AccessDeniedException",
                "BadRequestException",
                "UnrecognizedClientException",
            ):
                logger.debug(
                    "GuardDuty not available in %s for account %s: %s",
                    region,
                    account_id,
                    error_code,
                )
            else:
                logger.warning(
                    "GuardDuty collection failed in %s: %s", region, e
                )
            return None
