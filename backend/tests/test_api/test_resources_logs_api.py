"""Tests for logs and activity API endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.activity import ActivityResponse
from src.models.logs import LogEntry, LogQueryResponse, LogsResponse
from src.models.resource import Resource


@pytest.fixture
async def client() -> AsyncClient:
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]


def _mock_resource() -> Resource:
    return Resource(
        resource_id="func-123",
        resource_type="AWS::Lambda::Function",
        region="us-east-1",
        account_id="123456789012",
        name="my-func",
        service="Lambda",
        status="active",
    )


@pytest.mark.asyncio
async def test_get_resource_logs(client: AsyncClient) -> None:
    mock_logs = LogsResponse(
        log_group="/aws/lambda/my-func",
        entries=[
            LogEntry(
                timestamp="2024-01-15T10:00:00+00:00",
                message="Hello world",
                log_stream="stream-1",
                ingestion_time="2024-01-15T10:00:01+00:00",
            )
        ],
        next_token=None,
    )

    with (
        patch(
            "src.api.resources._resource_service.get_resource_detail",
            new_callable=AsyncMock,
            return_value=_mock_resource(),
        ),
        patch(
            "src.api.resources._logs_service.get_resource_logs",
            new_callable=AsyncMock,
            return_value=mock_logs,
        ),
    ):
        response = await client.get("/api/resources/logs?resource_id=func-123")

    assert response.status_code == 200
    data = response.json()
    assert data["log_group"] == "/aws/lambda/my-func"
    assert len(data["entries"]) == 1


@pytest.mark.asyncio
async def test_get_resource_logs_not_found(client: AsyncClient) -> None:
    with patch(
        "src.api.resources._resource_service.get_resource_detail",
        new_callable=AsyncMock,
        return_value=None,
    ):
        response = await client.get("/api/resources/logs?resource_id=missing")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_query_resource_logs(client: AsyncClient) -> None:
    mock_result = LogQueryResponse(
        query_id="q-123",
        status="complete",
        results=[
            LogEntry(
                timestamp="2024-01-15T10:00:00+00:00",
                message="matched log",
            )
        ],
    )

    with (
        patch(
            "src.api.resources._resource_service.get_resource_detail",
            new_callable=AsyncMock,
            return_value=_mock_resource(),
        ),
        patch(
            "src.api.resources._logs_service.query_resource_logs",
            new_callable=AsyncMock,
            return_value=mock_result,
        ),
    ):
        response = await client.get("/api/resources/logs/query?resource_id=func-123&q=test")

    assert response.status_code == 200
    data = response.json()
    assert data["query_id"] == "q-123"
    assert data["status"] == "complete"


@pytest.mark.asyncio
async def test_get_resource_activity(client: AsyncClient) -> None:
    mock_activity = ActivityResponse(
        resource_id="func-123",
        events=[],
        cached_at="2024-01-15T10:45:00+00:00",
    )

    with (
        patch(
            "src.api.resources._resource_service.get_resource_detail",
            new_callable=AsyncMock,
            return_value=_mock_resource(),
        ),
        patch(
            "src.api.resources._cloudtrail_service.get_resource_activity",
            new_callable=AsyncMock,
            return_value=mock_activity,
        ),
    ):
        response = await client.get("/api/resources/activity?resource_id=func-123&days=7")

    assert response.status_code == 200
    data = response.json()
    assert data["resource_id"] == "func-123"


@pytest.mark.asyncio
async def test_get_resource_activity_not_found(client: AsyncClient) -> None:
    with patch(
        "src.api.resources._resource_service.get_resource_detail",
        new_callable=AsyncMock,
        return_value=None,
    ):
        response = await client.get("/api/resources/activity?resource_id=missing")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_logs_invalid_limit(client: AsyncClient) -> None:
    with patch(
        "src.api.resources._resource_service.get_resource_detail",
        new_callable=AsyncMock,
        return_value=_mock_resource(),
    ):
        response = await client.get("/api/resources/logs?resource_id=func-123&limit=0")

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_activity_invalid_days(client: AsyncClient) -> None:
    with patch(
        "src.api.resources._resource_service.get_resource_detail",
        new_callable=AsyncMock,
        return_value=_mock_resource(),
    ):
        response = await client.get("/api/resources/activity?resource_id=func-123&days=0")

    assert response.status_code == 422
