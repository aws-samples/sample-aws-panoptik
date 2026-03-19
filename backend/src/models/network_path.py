"""Pydantic models for network path tracing."""

from pydantic import BaseModel, Field


class PathSegment(BaseModel):
    """A single hop in a network path."""

    resource_id: str
    resource_type: str = ""
    relationship_type: str = ""  # e.g., "is_in_vpc", "is_in_subnet"


class NetworkPathResponse(BaseModel):
    """Network path tracing result for a resource."""

    resource_arn: str
    paths: list[list[PathSegment]] = Field(default_factory=list)
    depth: int = 0
