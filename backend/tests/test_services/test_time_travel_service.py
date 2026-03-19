"""Tests for time travel service."""

from unittest.mock import AsyncMock, patch

import pytest

from src.models.time_travel import DailySnapshot, RegionSnapshot
from src.services.time_travel_service import TimeTravelService


@pytest.fixture
def service() -> TimeTravelService:
    return TimeTravelService()


@pytest.mark.asyncio
async def test_get_daily_snapshot_from_cache(service: TimeTravelService) -> None:
    """Test that cached daily snapshots are returned."""
    cached_data = {
        "date": "2026-03-01",
        "regions": [
            {
                "region": "us-east-1",
                "resource_count": 15,
                "alarm_count": 2,
                "health_status": "healthy",
            },
        ],
    }

    with patch(
        "src.services.time_travel_service.cache_get_json",
        new_callable=AsyncMock,
        return_value=cached_data,
    ):
        result = await service.get_daily_snapshot("2026-03-01")

    assert isinstance(result, DailySnapshot)
    assert result.date == "2026-03-01"
    assert len(result.regions) == 1
    assert result.regions[0].region == "us-east-1"
    assert result.regions[0].resource_count == 15


@pytest.mark.asyncio
async def test_get_daily_snapshot_cache_miss(service: TimeTravelService) -> None:
    """Test fallback when cache is empty."""
    with (
        patch(
            "src.services.time_travel_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=None,
        ),
        patch(
            "src.services.time_travel_service.cache_set_json",
            new_callable=AsyncMock,
            return_value=True,
        ),
        patch(
            "src.services.time_travel_service.get_enabled_accounts",
            return_value=[],
        ),
    ):
        result = await service.get_daily_snapshot("2026-03-01")

    assert isinstance(result, DailySnapshot)
    assert result.date == "2026-03-01"
    # Should return regions from metadata even with no account data
    assert len(result.regions) > 0


@pytest.mark.asyncio
async def test_get_history_range_from_cache(service: TimeTravelService) -> None:
    """Test that cached range data is returned."""
    cached_data = {
        "snapshots": [
            {
                "date": "2026-03-01",
                "regions": [
                    {"region": "us-east-1", "resource_count": 5, "alarm_count": 0, "health_status": "healthy"},
                ],
            },
        ],
        "start_date": "2026-03-01",
        "end_date": "2026-03-01",
    }

    with patch(
        "src.services.time_travel_service.cache_get_json",
        new_callable=AsyncMock,
        return_value=cached_data,
    ):
        result = await service.get_history_range(days=1)

    assert len(result.snapshots) == 1
    assert result.snapshots[0].date == "2026-03-01"


@pytest.mark.asyncio
async def test_build_from_cache(service: TimeTravelService) -> None:
    """Test building snapshots from date-keyed Redis entries."""
    from src.models.account import MonitoredAccount

    account = MonitoredAccount(
        account_id="123456789012",
        name="Test",
        role_arn="arn:aws:iam::123456789012:role/Test",
        external_id="ext",
        enabled=True,
    )

    region_data = [
        {"region": "us-east-1", "resource_count": 10, "alarm_count": 1, "health_status": "healthy"},
        {"region": "eu-west-1", "resource_count": 3, "alarm_count": 0, "health_status": "healthy"},
    ]

    with (
        patch(
            "src.services.time_travel_service.get_enabled_accounts",
            return_value=[account],
        ),
        patch(
            "src.services.time_travel_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=region_data,
        ),
    ):
        result = await service._build_from_cache("2026-03-01")

    assert len(result) == 2
    assert result[0].region == "us-east-1"
    assert result[0].resource_count == 10
    assert result[1].region == "eu-west-1"
