"""Tag compliance Pydantic models."""

from __future__ import annotations

from pydantic import BaseModel


class TagComplianceSummary(BaseModel):
    """Tag compliance summary."""

    total_resources: int
    compliant_resources: int
    compliance_percentage: float
    missing_tags: dict[str, int]  # tag_name -> count of resources missing it


class NonCompliantResource(BaseModel):
    """A resource missing required tags."""

    resource_arn: str
    resource_type: str
    region: str
    existing_tags: dict[str, str]
    missing_tags: list[str]


class NonCompliantResourcesResponse(BaseModel):
    """Paginated non-compliant resources response."""

    resources: list[NonCompliantResource]
    total: int
    next_offset: int | None = None
