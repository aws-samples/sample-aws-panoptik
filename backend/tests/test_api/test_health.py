"""Tests for the health check endpoint."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app


@pytest.fixture
async def client() -> AsyncClient:
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]


@pytest.mark.asyncio
async def test_health_check_healthy(client: AsyncClient) -> None:
    """Test health endpoint when Redis is connected."""
    mock_redis = AsyncMock()
    mock_redis.ping.return_value = True

    with patch("src.services.cache_service._redis_client", mock_redis):
        response = await client.get("/api/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert data["redis"] == "connected"


@pytest.mark.asyncio
async def test_health_check_degraded(client: AsyncClient) -> None:
    """Test health endpoint when Redis is unavailable."""
    with patch("src.services.cache_service._redis_client", None):
        with patch("src.services.cache_service.get_redis_client", return_value=None):
            response = await client.get("/api/health")

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "degraded"
    assert data["redis"] == "unavailable"


@pytest.mark.asyncio
async def test_health_response_has_security_headers(client: AsyncClient) -> None:
    """Test that security headers are present on health response."""
    with patch("src.services.cache_service._redis_client", None):
        with patch("src.services.cache_service.get_redis_client", return_value=None):
            response = await client.get("/api/health")

    assert response.headers.get("X-Content-Type-Options") == "nosniff"
    assert response.headers.get("X-Frame-Options") == "DENY"
    assert "Content-Security-Policy" in response.headers
    # HSTS should NOT be present in dev environment
    assert "Strict-Transport-Security" not in response.headers


@pytest.mark.asyncio
async def test_health_response_has_request_id(client: AsyncClient) -> None:
    """Test that X-Request-ID header is set."""
    with patch("src.services.cache_service._redis_client", None):
        with patch("src.services.cache_service.get_redis_client", return_value=None):
            response = await client.get("/api/health")

    assert "X-Request-ID" in response.headers
