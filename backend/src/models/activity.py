"""Pydantic models for CloudTrail activity data."""

from pydantic import BaseModel, Field


class ActivityEvent(BaseModel):
    """A single CloudTrail event."""

    event_name: str
    event_time: str
    username: str = ""
    source_ip: str = ""
    event_source: str = ""
    read_only: bool = True
    error_code: str | None = None
    error_message: str | None = None


class ActivityResponse(BaseModel):
    """Response containing CloudTrail activity for a resource."""

    resource_id: str
    events: list[ActivityEvent] = Field(default_factory=list)
    cached_at: str | None = None
