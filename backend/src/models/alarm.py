"""Pydantic models for CloudWatch alarms."""

from pydantic import BaseModel


class AlarmSummary(BaseModel):
    """Summary of a CloudWatch alarm."""

    alarm_name: str
    alarm_arn: str
    state: str
    severity: str = "unknown"
    resource_id: str = ""
    region: str = ""
    account_id: str = ""


class Alarm(AlarmSummary):
    """Full alarm detail."""

    description: str = ""
    namespace: str = ""
    metric_name: str = ""
    threshold: float | None = None
    comparison_operator: str = ""
    evaluation_periods: int = 0
    actions_enabled: bool = True
