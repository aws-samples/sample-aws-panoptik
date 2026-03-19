"""Tests for security API endpoints."""

from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.security import SecurityFinding, SecurityFindingsResponse, SecuritySummary


@pytest.fixture
async def client() -> AsyncClient:
    """Create async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac  # type: ignore[misc]


@pytest.mark.asyncio
async def test_get_security_findings(client: AsyncClient) -> None:
    """Test GET /api/security/findings returns findings."""
    mock_response = SecurityFindingsResponse(
        findings=[
            SecurityFinding(
                finding_id="sh-1",
                source="SecurityHub",
                title="Test finding",
                description="A test finding",
                severity="HIGH",
                status="NEW",
                resource_arn="arn:aws:s3:::bucket",
                resource_type="AwsS3Bucket",
                region="us-east-1",
                account_id="123",
                created_at="2026-01-01",
                updated_at="2026-01-01",
                compliance_status="FAILED",
                recommendation="Fix it",
            )
        ],
        total=1,
        next_offset=None,
    )

    with patch(
        "src.api.security._security_service.get_findings",
        new_callable=AsyncMock,
        return_value=mock_response,
    ):
        response = await client.get("/api/security/findings")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["findings"][0]["severity"] == "HIGH"
    assert data["findings"][0]["compliance_status"] == "FAILED"


@pytest.mark.asyncio
async def test_get_security_summary(client: AsyncClient) -> None:
    """Test GET /api/security/summary returns summary."""
    mock_summary = SecuritySummary(
        total_findings=5,
        by_severity={"CRITICAL": 1, "HIGH": 2, "MEDIUM": 2},
        by_region={"us-east-1": 3, "eu-west-1": 2},
        compliance_score=72.5,
        trend=[],
    )

    with patch(
        "src.api.security._security_service.get_security_summary",
        new_callable=AsyncMock,
        return_value=mock_summary,
    ):
        response = await client.get("/api/security/summary")

    assert response.status_code == 200
    data = response.json()
    assert data["total_findings"] == 5
    assert data["compliance_score"] == 72.5


@pytest.mark.asyncio
async def test_get_security_findings_with_filters(client: AsyncClient) -> None:
    """Test GET /api/security/findings with query params."""
    mock_response = SecurityFindingsResponse(
        findings=[], total=0, next_offset=None,
    )

    with patch(
        "src.api.security._security_service.get_findings",
        new_callable=AsyncMock,
        return_value=mock_response,
    ) as mock_fn:
        response = await client.get(
            "/api/security/findings?severity=CRITICAL&region=us-east-1&account_id=123"
        )

    assert response.status_code == 200
    mock_fn.assert_called_once()
    call_kwargs = mock_fn.call_args[1]
    assert call_kwargs["severity"] == "CRITICAL"
    assert call_kwargs["region"] == "us-east-1"
    assert call_kwargs["account_id"] == "123"
