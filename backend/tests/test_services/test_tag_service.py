"""Tests for tag compliance service."""

from unittest.mock import AsyncMock, patch

import pytest

from src.models.account import MonitoredAccount
from src.services.tag_service import TagService

_TEST_ACCOUNT = MonitoredAccount(
    account_id="123", name="Test", role_arn="", external_id="", enabled=True,
)


@pytest.mark.asyncio
async def test_get_tag_compliance_summary() -> None:
    """Test compliance summary aggregation."""
    service = TagService()

    cached = {
        "total_resources": 50,
        "compliant_resources": 40,
        "compliance_percentage": 80.0,
        "missing_tags": {"Environment": 5, "Team": 8},
    }

    with (
        patch(
            "src.services.tag_service.get_enabled_accounts",
            return_value=[_TEST_ACCOUNT],
        ),
        patch(
            "src.services.tag_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=cached,
        ),
    ):
        result = await service.get_tag_compliance()

    assert result.total_resources == 50
    assert result.compliant_resources == 40
    assert result.compliance_percentage == 80.0
    assert result.missing_tags["Environment"] == 5


@pytest.mark.asyncio
async def test_get_non_compliant_resources() -> None:
    """Test non-compliant resources pagination."""
    service = TagService()

    cached = [
        {
            "resource_arn": "arn:aws:s3:::bucket-1",
            "resource_type": "s3",
            "region": "us-east-1",
            "existing_tags": {"Name": "bucket-1"},
            "missing_tags": ["Environment"],
        },
        {
            "resource_arn": "arn:aws:ec2:us-east-1:123:instance/i-abc",
            "resource_type": "ec2",
            "region": "us-east-1",
            "existing_tags": {},
            "missing_tags": ["Environment", "Team"],
        },
    ]

    with (
        patch(
            "src.services.tag_service.get_enabled_accounts",
            return_value=[_TEST_ACCOUNT],
        ),
        patch(
            "src.services.tag_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=cached,
        ),
    ):
        result = await service.get_non_compliant_resources(limit=1)

    assert result.total == 2
    assert len(result.resources) == 1
    assert result.next_offset == 1


@pytest.mark.asyncio
async def test_get_tag_compliance_no_cache() -> None:
    """Test compliance when cache is empty."""
    service = TagService()

    with (
        patch(
            "src.services.tag_service.get_enabled_accounts",
            return_value=[_TEST_ACCOUNT],
        ),
        patch(
            "src.services.tag_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=None,
        ),
    ):
        result = await service.get_tag_compliance()

    assert result.total_resources == 0
    assert result.compliance_percentage == 100.0
