"""Pydantic models for CloudWatch Logs data."""

from pydantic import BaseModel, Field


class LogEntry(BaseModel):
    """A single log event."""

    timestamp: str
    message: str
    log_stream: str = ""
    ingestion_time: str = ""


class LogsResponse(BaseModel):
    """Response from FilterLogEvents."""

    log_group: str
    entries: list[LogEntry] = Field(default_factory=list)
    next_token: str | None = None


class LogQueryResponse(BaseModel):
    """Response from Logs Insights query."""

    query_id: str
    status: str
    results: list[LogEntry] = Field(default_factory=list)
