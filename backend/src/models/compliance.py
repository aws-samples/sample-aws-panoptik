"""Compliance Pydantic models."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel


class GradeLetter(str, Enum):
    """Letter grade for compliance scoring."""

    A = "A"
    B = "B"
    C = "C"
    D = "D"
    F = "F"


def calculate_grade(percentage: float) -> GradeLetter:
    """Calculate letter grade from compliance percentage."""
    if percentage >= 90.0:
        return GradeLetter.A
    if percentage >= 80.0:
        return GradeLetter.B
    if percentage >= 70.0:
        return GradeLetter.C
    if percentage >= 60.0:
        return GradeLetter.D
    return GradeLetter.F


class ComplianceFramework(BaseModel):
    """A compliance framework definition."""

    id: str
    name: str
    version: str
    control_count: int
    is_builtin: bool = True
    coming_soon: bool = False


class ComplianceControl(BaseModel):
    """A single compliance control evaluation result."""

    control_id: str
    name: str
    description: str
    status: Literal["PASS", "FAIL"]
    severity: Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]
    category: str
    affected_resource_count: int = 0
    remediation: str = ""
    iac_snippet: str | None = None
    frameworks: list[str] = []
    is_builtin: bool = True


class ComplianceResource(BaseModel):
    """A non-compliant resource."""

    resource_id: str
    resource_arn: str
    resource_type: str
    region: str
    account_id: str
    violation: str
    resource_name: str = ""


class ComplianceCategoryScore(BaseModel):
    """Category-level compliance score."""

    name: str
    score: float
    passing: int
    failing: int


class ComplianceTrendPoint(BaseModel):
    """A single point in compliance trend data."""

    date: str
    percentage: float


class ComplianceEvaluation(BaseModel):
    """Full compliance evaluation result for a framework."""

    framework_id: str
    framework_name: str
    evaluated_at: str
    grade: GradeLetter
    compliance_percentage: float
    total_controls: int
    passing: int
    failing: int
    categories: list[ComplianceCategoryScore]
    controls: list[ComplianceControl]
    trend: list[ComplianceTrendPoint]


class ComplianceFrameworksResponse(BaseModel):
    """Response for GET /api/compliance/frameworks."""

    frameworks: list[ComplianceFramework]


class ComplianceControlResourcesResponse(BaseModel):
    """Response for GET /api/compliance/controls/{control_id}/resources."""

    control_id: str
    control_name: str
    resources: list[ComplianceResource]
    total: int


class ComplianceRulesResponse(BaseModel):
    """Response for GET /api/compliance/rules."""

    framework_id: str
    rules: list[ComplianceControl]
    total: int
