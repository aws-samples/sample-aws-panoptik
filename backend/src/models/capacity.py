"""Pydantic models for predictive capacity planning."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class UrgencyLevel(str, Enum):
    """Urgency level for capacity alerts."""

    CRITICAL = "critical"  # < 7 days
    WARNING = "warning"  # 7-30 days
    INFO = "info"  # 30-90 days


class ForecastDataPoint(BaseModel):
    """A single data point in a forecast series."""

    timestamp: str
    value: float
    is_forecast: bool = False


class ForecastResponse(BaseModel):
    """Forecast response for a resource metric."""

    resource_id: str
    resource_type: str = ""
    metric_name: str = ""
    region: str = ""
    account_id: str = ""
    horizon: str = "30d"
    data_points: list[ForecastDataPoint] = Field(default_factory=list)
    threshold: float | None = None
    days_until_breach: float | None = None
    slope: float = 0.0


class CapacityAlert(BaseModel):
    """Alert for a resource approaching capacity."""

    resource_id: str
    resource_type: str = ""
    metric_name: str = ""
    region: str = ""
    account_id: str = ""
    current_value: float = 0.0
    threshold: float = 0.0
    days_until_breach: float = 0.0
    urgency: UrgencyLevel = UrgencyLevel.INFO
    recommended_action: str = ""
    created_at: str = ""


class AlertsByUrgency(BaseModel):
    """Alert count for one urgency level."""

    urgency: UrgencyLevel
    count: int = 0


class CapacitySummary(BaseModel):
    """Summary of capacity alerts."""

    total_alerts: int = 0
    critical_count: int = 0
    warning_count: int = 0
    info_count: int = 0
    by_urgency: list[AlertsByUrgency] = Field(default_factory=list)
    as_of: str = ""


class CapacityAlertList(BaseModel):
    """List of capacity alerts."""

    alerts: list[CapacityAlert] = Field(default_factory=list)
    total: int = 0
