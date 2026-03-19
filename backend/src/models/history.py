"""Pydantic models for resource config history (time-travel)."""

from typing import Any

from pydantic import BaseModel, Field


class ResourceSnapshot(BaseModel):
    """A single point-in-time snapshot of resource configuration."""

    timestamp: str
    configuration: dict[str, Any] = Field(default_factory=dict)
    resource_type: str = ""
    resource_id: str = ""


class ConfigDiff(BaseModel):
    """A single field difference between two snapshots."""

    field: str
    before: Any = None
    after: Any = None


class HistoryResponse(BaseModel):
    """Response containing resource history snapshots."""

    snapshots: list[ResourceSnapshot] = Field(default_factory=list)


class DiffResponse(BaseModel):
    """Response containing config diffs between two timestamps."""

    diffs: list[ConfigDiff] = Field(default_factory=list)
    timestamp_a: str = ""
    timestamp_b: str = ""
