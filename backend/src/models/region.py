"""Pydantic models for AWS regions."""

from pydantic import BaseModel, Field


class ServiceBreakdown(BaseModel):
    """Service with resource count and health for region summary cards."""

    service_name: str
    resource_count: int = 0
    health_status: str = "unknown"


class RegionSummary(BaseModel):
    """Summary of a region with resource counts and health."""

    region: str
    name: str
    latitude: float
    longitude: float
    resource_count: int = 0
    alarm_count: int = 0
    health_status: str = "unknown"
    top_services: list[ServiceBreakdown] = Field(default_factory=list)


class RegionListResponse(BaseModel):
    """Response for the regions list endpoint."""

    regions: list[RegionSummary]
