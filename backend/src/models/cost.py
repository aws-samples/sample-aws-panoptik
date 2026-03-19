"""Pydantic models for cost data."""

from pydantic import BaseModel, Field


class CostDataPoint(BaseModel):
    """A single cost data point."""

    date: str
    amount: float
    currency: str = "USD"


class CostByService(BaseModel):
    """Cost breakdown for a single service."""

    service_name: str
    amount: float
    currency: str = "USD"


class CostByRegion(BaseModel):
    """Cost breakdown for a single region."""

    region: str
    amount: float
    currency: str = "USD"


class CostSummary(BaseModel):
    """Aggregated cost summary."""

    total_daily: float = 0.0
    total_monthly: float = 0.0
    currency: str = "USD"
    by_service: list[CostByService] = Field(default_factory=list)
    by_region: list[CostByRegion] = Field(default_factory=list)
    as_of: str = ""


class CostTrend(BaseModel):
    """Cost trend over time."""

    period: str
    data_points: list[CostDataPoint] = Field(default_factory=list)
    currency: str = "USD"
