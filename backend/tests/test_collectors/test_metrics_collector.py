"""Tests for metrics collector."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.collectors.metrics_collector import MetricsCollector


@pytest.mark.asyncio
async def test_metrics_collector_no_accounts() -> None:
    """Test metrics collector exits gracefully with no accounts."""
    collector = MetricsCollector()
    with patch.object(collector, "get_accounts", return_value=[]):
        await collector.run()


@pytest.mark.asyncio
async def test_metrics_collector_no_alarms() -> None:
    """Test metrics collector skips regions with no alarms."""
    collector = MetricsCollector()
    with (
        patch.object(
            collector,
            "get_accounts",
            return_value=[
                {"account_id": "123", "role_arn": "arn:role", "external_id": "ext"},
            ],
        ),
        patch.object(collector, "get_regions", return_value=["us-east-1"]),
        patch(
            "src.collectors.metrics_collector.cache_get_json",
            new_callable=AsyncMock,
            return_value=None,
        ),
    ):
        await collector.run()
