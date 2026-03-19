"""Pydantic models for CloudWatch metric data."""

from pydantic import BaseModel, Field


class MetricDataPoint(BaseModel):
    """Single metric data point."""

    timestamp: str
    value: float


class MetricSeries(BaseModel):
    """A time series of metric data points."""

    metric_name: str
    namespace: str
    unit: str = ""
    data_points: list[MetricDataPoint] = Field(default_factory=list)


class MetricsResponse(BaseModel):
    """Response containing multiple metric series for a resource."""

    resource_id: str
    resource_type: str
    period: str
    series: list[MetricSeries] = Field(default_factory=list)
