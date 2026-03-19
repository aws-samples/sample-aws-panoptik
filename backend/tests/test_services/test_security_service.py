"""Tests for security service: cache reading and aggregation."""

from unittest.mock import AsyncMock, patch

import pytest

from src.models.account import MonitoredAccount
from src.services.security_service import SecurityService

_TEST_ACCOUNT = MonitoredAccount(
    account_id="123", name="Test", role_arn="", external_id="", enabled=True,
)

_SAMPLE_FINDINGS = [
    {
        "finding_id": "f1",
        "source": "SecurityHub",
        "title": "Public S3",
        "description": "desc",
        "severity": "CRITICAL",
        "status": "NEW",
        "resource_arn": "arn:aws:s3:::bucket",
        "resource_type": "AwsS3Bucket",
        "region": "us-east-1",
        "account_id": "123",
        "created_at": "",
        "updated_at": "",
        "compliance_status": "FAILED",
        "recommendation": None,
    },
    {
        "finding_id": "f2",
        "source": "GuardDuty",
        "title": "Unusual call",
        "description": "desc",
        "severity": "MEDIUM",
        "status": "NEW",
        "resource_arn": None,
        "resource_type": None,
        "region": "us-east-1",
        "account_id": "123",
        "created_at": "",
        "updated_at": "",
        "compliance_status": None,
        "recommendation": None,
    },
]


def _mock_cache_for_region(expected_key: str, data: object) -> AsyncMock:
    """Create a mock that returns data only for the expected cache key."""

    async def _side_effect(key: str) -> object:
        if key == expected_key:
            return data
        return None

    return AsyncMock(side_effect=_side_effect)


@pytest.mark.asyncio
async def test_get_findings_returns_sorted() -> None:
    """Test that findings are sorted by severity priority."""
    service = SecurityService()

    with (
        patch(
            "src.services.security_service.get_enabled_accounts",
            return_value=[_TEST_ACCOUNT],
        ),
        patch(
            "src.services.security_service.cache_get_json",
            side_effect=_mock_cache_for_region(
                "security:findings:123:us-east-1", _SAMPLE_FINDINGS
            ).side_effect,
        ),
    ):
        result = await service.get_findings(region="us-east-1")

    assert result.total == 2
    assert result.findings[0].severity == "CRITICAL"
    assert result.findings[1].severity == "MEDIUM"


@pytest.mark.asyncio
async def test_get_findings_filter_severity() -> None:
    """Test severity filter."""
    service = SecurityService()

    with (
        patch(
            "src.services.security_service.get_enabled_accounts",
            return_value=[_TEST_ACCOUNT],
        ),
        patch(
            "src.services.security_service.cache_get_json",
            side_effect=_mock_cache_for_region(
                "security:findings:123:us-east-1", _SAMPLE_FINDINGS
            ).side_effect,
        ),
    ):
        result = await service.get_findings(region="us-east-1", severity="CRITICAL")

    assert result.total == 1
    assert result.findings[0].severity == "CRITICAL"


@pytest.mark.asyncio
async def test_get_security_summary() -> None:
    """Test summary aggregation."""
    service = SecurityService()

    with (
        patch(
            "src.services.security_service.get_enabled_accounts",
            return_value=[_TEST_ACCOUNT],
        ),
        patch(
            "src.services.security_service.cache_get_json",
            side_effect=_mock_cache_for_region(
                "security:findings:123:us-east-1", _SAMPLE_FINDINGS
            ).side_effect,
        ),
    ):
        summary = await service.get_security_summary()

    assert summary.total_findings == 2
    assert summary.by_severity.get("CRITICAL") == 1
    assert summary.by_severity.get("MEDIUM") == 1
    assert summary.by_region.get("us-east-1") == 2


@pytest.mark.asyncio
async def test_get_resource_findings() -> None:
    """Test per-resource findings lookup."""
    service = SecurityService()
    resource_findings = [_SAMPLE_FINDINGS[0]]

    with (
        patch(
            "src.services.security_service.get_enabled_accounts",
            return_value=[_TEST_ACCOUNT],
        ),
        patch(
            "src.services.security_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=resource_findings,
        ),
    ):
        result = await service.get_resource_findings("arn:aws:s3:::bucket")

    assert len(result) == 1
    assert result[0].finding_id == "f1"
