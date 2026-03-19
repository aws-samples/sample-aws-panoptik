"""Tests for resource service: filtering, pagination, region summary building."""

import json
from unittest.mock import AsyncMock, patch

import pytest

from src.models.account import MonitoredAccount
from src.services.resource_service import ResourceService


@pytest.fixture
def service() -> ResourceService:
    return ResourceService()


@pytest.fixture
def mock_accounts() -> list[MonitoredAccount]:
    return [
        MonitoredAccount(
            account_id="123456789012",
            name="Test",
            role_arn="arn:aws:iam::123456789012:role/Test",
            external_id="ext",
            enabled=True,
        ),
    ]


@pytest.mark.asyncio
async def test_get_regions_from_cache(
    service: ResourceService,
    mock_accounts: list[MonitoredAccount],
    sample_region_summaries: list[dict[str, object]],
) -> None:
    """Test get_regions reads from Redis cache."""
    with (
        patch(
            "src.services.resource_service.get_enabled_accounts",
            return_value=mock_accounts,
        ),
        patch(
            "src.services.resource_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=sample_region_summaries,
        ),
    ):
        regions = await service.get_regions()

    # Should include cached region + all other regions from metadata
    assert len(regions) >= 1
    us_east = next((r for r in regions if r.region == "us-east-1"), None)
    assert us_east is not None
    assert us_east.resource_count == 2


@pytest.mark.asyncio
async def test_get_regions_cache_miss(
    service: ResourceService,
    mock_accounts: list[MonitoredAccount],
) -> None:
    """Test get_regions returns empty regions when cache is empty."""
    with (
        patch(
            "src.services.resource_service.get_enabled_accounts",
            return_value=mock_accounts,
        ),
        patch(
            "src.services.resource_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=None,
        ),
    ):
        regions = await service.get_regions()

    # Should still return all regions from metadata, all with count 0
    assert len(regions) >= 25
    for r in regions:
        assert r.resource_count == 0


@pytest.mark.asyncio
async def test_get_region_resources_pagination(
    service: ResourceService,
    mock_accounts: list[MonitoredAccount],
    sample_resource_data: list[dict[str, object]],
) -> None:
    """Test resource pagination."""
    with (
        patch(
            "src.services.resource_service.get_enabled_accounts",
            return_value=mock_accounts,
        ),
        patch(
            "src.services.resource_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=sample_resource_data,
        ),
    ):
        result = await service.get_region_resources("us-east-1", page=1, page_size=1)

    assert result.total == 2
    assert len(result.items) == 1
    assert result.page == 1
    assert result.page_size == 1


@pytest.mark.asyncio
async def test_get_region_resources_filter_by_service(
    service: ResourceService,
    mock_accounts: list[MonitoredAccount],
    sample_resource_data: list[dict[str, object]],
) -> None:
    """Test filtering resources by service."""
    with (
        patch(
            "src.services.resource_service.get_enabled_accounts",
            return_value=mock_accounts,
        ),
        patch(
            "src.services.resource_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=sample_resource_data,
        ),
    ):
        result = await service.get_region_resources("us-east-1", service="EC2")

    assert result.total == 1
    assert result.items[0].service == "EC2"


@pytest.mark.asyncio
async def test_get_region_resources_filter_by_status(
    service: ResourceService,
    mock_accounts: list[MonitoredAccount],
    sample_resource_data: list[dict[str, object]],
) -> None:
    """Test filtering resources by status."""
    with (
        patch(
            "src.services.resource_service.get_enabled_accounts",
            return_value=mock_accounts,
        ),
        patch(
            "src.services.resource_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=sample_resource_data,
        ),
    ):
        result = await service.get_region_resources("us-east-1", status="active")

    assert result.total == 2


@pytest.mark.asyncio
async def test_get_resource_detail_found(
    service: ResourceService,
    mock_accounts: list[MonitoredAccount],
) -> None:
    """Test getting resource detail when found in cache."""
    resource_data = {
        "resource_id": "i-0abc123",
        "resource_type": "AWS::EC2::Instance",
        "region": "us-east-1",
        "account_id": "123456789012",
        "name": "test",
        "service": "EC2",
        "status": "active",
        "tags": {},
        "arn": "arn:aws:ec2:...",
        "configuration": {},
        "relationships": [],
    }
    with (
        patch(
            "src.services.resource_service.get_enabled_accounts",
            return_value=mock_accounts,
        ),
        patch(
            "src.services.resource_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=resource_data,
        ),
    ):
        resource = await service.get_resource_detail("i-0abc123")

    assert resource is not None
    assert resource.resource_id == "i-0abc123"


@pytest.mark.asyncio
async def test_get_resource_detail_not_found(
    service: ResourceService,
    mock_accounts: list[MonitoredAccount],
) -> None:
    """Test getting resource detail when not in cache."""
    with (
        patch(
            "src.services.resource_service.get_enabled_accounts",
            return_value=mock_accounts,
        ),
        patch(
            "src.services.resource_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=None,
        ),
    ):
        resource = await service.get_resource_detail("nonexistent")

    assert resource is None


@pytest.mark.asyncio
async def test_page_size_capped_at_200(
    service: ResourceService,
    mock_accounts: list[MonitoredAccount],
) -> None:
    """Test that page_size is capped at 200."""
    with (
        patch(
            "src.services.resource_service.get_enabled_accounts",
            return_value=mock_accounts,
        ),
        patch(
            "src.services.resource_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=[],
        ),
    ):
        result = await service.get_region_resources("us-east-1", page_size=500)

    assert result.page_size == 200
