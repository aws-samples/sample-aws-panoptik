"""Drift detection Pydantic models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class StackDriftSummary(BaseModel):
    """Summary of drift status for a single CloudFormation stack."""

    stack_id: str
    stack_name: str
    region: str
    account_id: str
    total_resources: int = 0
    drifted_resources: int = 0
    drift_status: Literal["IN_SYNC", "DRIFTED", "NOT_CHECKED"] = "NOT_CHECKED"
    last_scanned: str | None = None


class PropertyDifference(BaseModel):
    """A single property difference between expected and actual."""

    path: str
    expected: str
    actual: str
    change_type: Literal["ADD", "REMOVE", "NOT_EQUAL"]


class ResourceDrift(BaseModel):
    """Drift details for a single CloudFormation resource."""

    resource_id: str
    logical_id: str
    physical_id: str
    resource_type: str
    stack_id: str
    stack_name: str
    drift_status: Literal["IN_SYNC", "MODIFIED", "DELETED", "NOT_CHECKED"]
    expected_properties: dict[str, object] = {}
    actual_properties: dict[str, object] = {}
    property_differences: list[PropertyDifference] = []
    severity: Literal["HIGH", "MEDIUM", "LOW"] = "MEDIUM"
    detected_at: str | None = None


class DriftDiff(BaseModel):
    """Side-by-side diff for a drifted resource."""

    declared: dict[str, object] = {}
    actual: dict[str, object] = {}
    changes: list[PropertyDifference] = []


class DriftSummary(BaseModel):
    """Aggregated drift summary across all stacks."""

    total_stacks: int = 0
    stacks_with_drift: int = 0
    total_drifted_resources: int = 0
    drift_percentage: float = 0.0
    last_scan_time: str | None = None


class DriftScanStatus(BaseModel):
    """Status of a drift scan operation."""

    scan_id: str
    status: Literal["IN_PROGRESS", "COMPLETED", "FAILED"] = "IN_PROGRESS"
    stacks_scanned: int = 0
    stacks_total: int = 0
    started_at: str | None = None
