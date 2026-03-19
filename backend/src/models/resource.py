"""Pydantic models for AWS resources."""  # noqa: A005

from pydantic import BaseModel, Field


class ResourceSummary(BaseModel):
    """Summary of an AWS resource for list views."""

    resource_id: str
    resource_type: str
    region: str
    account_id: str
    name: str = ""
    service: str = ""
    status: str = "unknown"
    tags: dict[str, str] = Field(default_factory=dict)
    alarm_description: str = ""


class Resource(ResourceSummary):
    """Full resource detail including configuration."""

    arn: str = ""
    configuration: dict[str, object] = Field(default_factory=dict)
    relationships: list[dict[str, str]] = Field(default_factory=list)


class ResourceListResponse(BaseModel):
    """Paginated response for resource lists."""

    items: list[ResourceSummary]
    total: int
    page: int
    page_size: int
