"""Pydantic models for DR readiness scorecard."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class DRGrade(str, Enum):
    """DR readiness letter grade."""

    A = "A"
    B = "B"
    C = "C"
    D = "D"
    F = "F"


class ResourceDRStatus(BaseModel):
    """DR readiness status for a single resource."""

    resource_id: str
    resource_type: str = ""
    region: str = ""
    account_id: str = ""
    backup_enabled: bool = False
    replication_enabled: bool = False
    multi_az: bool = False
    additional_checks: dict[str, bool] = Field(default_factory=dict)
    score: float = 0.0
    grade: DRGrade = DRGrade.F
    gaps: list[str] = Field(default_factory=list)


class ServiceDRScore(BaseModel):
    """Aggregated DR score for a service type."""

    service_name: str
    resource_count: int = 0
    protected_count: int = 0
    unprotected_count: int = 0
    average_score: float = 0.0
    grade: DRGrade = DRGrade.F


class DRScorecard(BaseModel):
    """Overall DR readiness scorecard."""

    overall_grade: DRGrade = DRGrade.A
    overall_score: float = 100.0
    total_resources: int = 0
    protected_count: int = 0
    unprotected_count: int = 0
    gap_count: int = 0
    services: list[ServiceDRScore] = Field(default_factory=list)
    as_of: str = ""


class DRGap(BaseModel):
    """A single DR gap for a resource."""

    resource_id: str
    resource_type: str = ""
    region: str = ""
    account_id: str = ""
    gap_type: str = ""
    recommendation: str = ""
    grade: DRGrade = DRGrade.F


class DRGapList(BaseModel):
    """List of DR gaps."""

    gaps: list[DRGap] = Field(default_factory=list)
    total: int = 0
