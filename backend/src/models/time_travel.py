"""Pydantic models for time travel (historical region snapshots)."""

from pydantic import BaseModel, Field


class RegionSnapshot(BaseModel):
    """Resource count snapshot for a single region at a point in time."""

    region: str
    resource_count: int = 0
    alarm_count: int = 0
    health_status: str = "unknown"


class DailySnapshot(BaseModel):
    """All region snapshots for a single date."""

    date: str
    regions: list[RegionSnapshot] = Field(default_factory=list)


class TimeTravelResponse(BaseModel):
    """Response containing historical snapshots across a date range."""

    snapshots: list[DailySnapshot] = Field(default_factory=list)
    start_date: str = ""
    end_date: str = ""
