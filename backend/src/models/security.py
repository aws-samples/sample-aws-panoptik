"""Security finding Pydantic models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class SecurityFinding(BaseModel):
    """Normalized security finding from Security Hub or GuardDuty."""

    finding_id: str
    source: Literal["SecurityHub", "GuardDuty"]
    title: str
    description: str
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFORMATIONAL"]
    status: str  # NEW, NOTIFIED, RESOLVED, SUPPRESSED
    resource_arn: str | None = None
    resource_type: str | None = None
    region: str
    account_id: str
    created_at: str
    updated_at: str
    compliance_status: str | None = None  # PASSED, FAILED, WARNING, NOT_AVAILABLE
    recommendation: str | None = None


class SecuritySummary(BaseModel):
    """Aggregated security summary."""

    total_findings: int
    by_severity: dict[str, int]
    by_region: dict[str, int]
    compliance_score: float  # 0.0 - 100.0
    trend: list[dict[str, object]]
    security_hub_enabled: bool = True


class SecurityFindingsResponse(BaseModel):
    """Paginated security findings response."""

    findings: list[SecurityFinding]
    total: int
    next_offset: int | None = None


class SecurityContext(BaseModel):
    """Security context extracted from AWS Config resource configuration."""

    encrypted_at_rest: bool | None = None
    encrypted_in_transit: bool | None = None
    public_access: bool | None = None
    iam_role: str | None = None
