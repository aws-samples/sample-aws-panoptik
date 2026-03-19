"""Compliance service backed by Security Hub findings."""

from __future__ import annotations

import logging
from typing import Any

from src.models.compliance import ComplianceControl, ComplianceResource
from src.services.cache_service import cache_get_json

logger = logging.getLogger(__name__)

FRAMEWORK_PREFIXES: dict[str, list[str]] = {
    "cis": ["CIS AWS Foundations"],
    "pci-dss": ["PCI DSS"],
    "aws-foundational": ["CIS AWS Foundational", "AWS Foundational"],
}

FRAMEWORK_NAMES: dict[str, str] = {
    "cis": "CIS AWS Foundations Benchmark",
    "pci-dss": "PCI DSS",
    "aws-foundational": "AWS Foundational Security Best Practices",
}


def _extract_category(title: str) -> str:
    """Extract a category from a Security Hub finding title."""
    # Titles often look like "[EC2.1] Amazon EC2 instances should ..."
    # or "CIS AWS Foundations 1.1 - ..."
    if title.startswith("[") and "]" in title:
        bracket = title[1 : title.index("]")]
        # bracket is e.g. "EC2.1", "S3.5", "IAM.4"
        dot_pos = bracket.find(".")
        if dot_pos > 0:
            return bracket[:dot_pos]
        return bracket
    # Fallback: try first word
    parts = title.split()
    if parts:
        return parts[0]
    return "General"


def _normalize_severity(severity: str) -> str:
    """Normalize severity to valid ComplianceControl values."""
    upper = severity.upper()
    if upper in ("CRITICAL", "HIGH", "MEDIUM", "LOW"):
        return upper
    if upper == "INFORMATIONAL":
        return "LOW"
    return "MEDIUM"


def _matches_framework(title: str, framework_id: str) -> bool:
    """Check if a finding title matches a framework."""
    prefixes = FRAMEWORK_PREFIXES.get(framework_id, [])
    if prefixes:
        return any(title.startswith(p) for p in prefixes)
    return False


def _is_securityhub_compliance_finding(finding: dict[str, Any]) -> bool:
    """Check if a finding has compliance status (i.e. is a standards check)."""
    return finding.get("compliance_status") is not None


class SecurityHubComplianceService:
    """Maps cached Security Hub findings to compliance controls."""

    async def evaluate_framework(
        self, framework_id: str
    ) -> tuple[list[ComplianceControl], dict[str, list[ComplianceResource]]]:
        """Evaluate a framework using Security Hub findings.

        Returns (controls, per_control_resources) where per_control_resources
        maps control_id -> list of non-compliant ComplianceResource.
        """
        findings = await self._load_securityhub_findings()
        grouped = self._group_findings_by_control(findings, framework_id)

        controls: list[ComplianceControl] = []
        per_control_resources: dict[str, list[ComplianceResource]] = {}

        for control_id, finding_group in grouped.items():
            control, resources = self._normalize_control(
                control_id, finding_group, framework_id
            )
            controls.append(control)
            if resources:
                per_control_resources[control_id] = resources

        return controls, per_control_resources

    async def get_controls_for_framework(
        self, framework_id: str
    ) -> list[ComplianceControl]:
        """Get controls (rules) for a framework without full evaluation."""
        findings = await self._load_securityhub_findings()
        grouped = self._group_findings_by_control(findings, framework_id)

        controls: list[ComplianceControl] = []
        for control_id, finding_group in grouped.items():
            representative = finding_group[0]
            controls.append(
                ComplianceControl(
                    control_id=control_id,
                    name=representative.get("title", ""),
                    description=representative.get("description", ""),
                    status="PASS",
                    severity=_normalize_severity(
                        representative.get("severity", "MEDIUM")
                    ),
                    category=_extract_category(representative.get("title", "")),
                    affected_resource_count=0,
                    frameworks=[framework_id],
                    is_builtin=True,
                )
            )

        return controls

    async def _load_securityhub_findings(self) -> list[dict[str, Any]]:
        """Load all Security Hub findings from cache across accounts/regions."""
        from src.services.account_service import get_enabled_accounts
        from src.utils.region_metadata import REGION_METADATA

        all_findings: list[dict[str, Any]] = []
        accounts = get_enabled_accounts()

        for acct in accounts:
            for region in REGION_METADATA:
                cached = await cache_get_json(
                    f"security:findings:{acct.account_id}:{region}"
                )
                if isinstance(cached, list):
                    for item in cached:
                        if isinstance(item, dict) and item.get("source") == "SecurityHub":
                            all_findings.append(item)

        logger.debug("Loaded %d Security Hub findings for compliance", len(all_findings))
        return all_findings

    def _group_findings_by_control(
        self, findings: list[dict[str, Any]], framework_id: str
    ) -> dict[str, list[dict[str, Any]]]:
        """Group findings by SecurityControlId, filtered by framework."""
        grouped: dict[str, list[dict[str, Any]]] = {}

        for finding in findings:
            if not _is_securityhub_compliance_finding(finding):
                continue

            title = finding.get("title", "")

            # For aws-foundational, include all compliance findings (it's the broadest)
            if framework_id == "aws-foundational" or _matches_framework(
                title, framework_id
            ):
                control_id = finding.get("finding_id", "")
                # Use generator_id-style key if available, else finding_id
                # Security Hub findings often have titles like "[EC2.1] ..."
                if title.startswith("[") and "]" in title:
                    control_id = title[1 : title.index("]")]
                elif "." in control_id:
                    # finding_id often has the control embedded
                    parts = control_id.rsplit("/", 1)
                    control_id = parts[-1] if len(parts) > 1 else control_id

                grouped.setdefault(control_id, []).append(finding)

        return grouped

    def _normalize_control(
        self,
        control_id: str,
        finding_group: list[dict[str, Any]],
        framework_id: str,
    ) -> tuple[ComplianceControl, list[ComplianceResource]]:
        """Map a group of findings for one control to a ComplianceControl + resources."""
        representative = finding_group[0]

        non_compliant = [
            f for f in finding_group if f.get("compliance_status") != "PASSED"
        ]
        status = "FAIL" if non_compliant else "PASS"

        resources: list[ComplianceResource] = []
        for f in non_compliant:
            resources.append(
                ComplianceResource(
                    resource_id=f.get("resource_arn", "").rsplit("/", 1)[-1]
                    or f.get("resource_arn", ""),
                    resource_arn=f.get("resource_arn", ""),
                    resource_type=f.get("resource_type", ""),
                    region=f.get("region", ""),
                    account_id=f.get("account_id", ""),
                    violation=representative.get("title", ""),
                )
            )

        control = ComplianceControl(
            control_id=control_id,
            name=representative.get("title", ""),
            description=representative.get("description", ""),
            status=status,
            severity=_normalize_severity(representative.get("severity", "MEDIUM")),
            category=_extract_category(representative.get("title", "")),
            affected_resource_count=len(non_compliant),
            remediation=representative.get("recommendation", "") or "",
            frameworks=[framework_id],
            is_builtin=True,
        )

        return control, resources
