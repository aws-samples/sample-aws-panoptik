"""Tests for cost collector."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.collectors.cost_collector import CostCollector


@pytest.mark.asyncio
async def test_cost_collector_no_accounts() -> None:
    """Test cost collector exits gracefully with no accounts."""
    collector = CostCollector()
    with patch.object(collector, "get_accounts", return_value=[]):
        await collector.run()


@pytest.mark.asyncio
async def test_cost_collector_access_denied() -> None:
    """Test cost collector handles AccessDeniedException gracefully."""
    collector = CostCollector()

    with (
        patch.object(
            collector,
            "get_accounts",
            return_value=[
                {"account_id": "123", "role_arn": "arn:role", "external_id": "ext"},
            ],
        ),
        patch.object(
            collector,
            "get_client_for_region",
            new_callable=AsyncMock,
            return_value=None,
        ),
    ):
        # Should not raise
        await collector.run()


@pytest.mark.asyncio
async def test_cost_collector_collects_daily() -> None:
    """Test cost collector processes daily cost data."""
    collector = CostCollector()

    mock_ce = MagicMock()
    mock_ce.get_cost_and_usage.return_value = {
        "ResultsByTime": [
            {
                "TimePeriod": {"Start": "2025-01-01", "End": "2025-01-02"},
                "Groups": [
                    {
                        "Keys": ["Amazon EC2"],
                        "Metrics": {"UnblendedCost": {"Amount": "10.50", "Unit": "USD"}},
                    },
                ],
                "Total": {"UnblendedCost": {"Amount": "10.50", "Unit": "USD"}},
            },
        ],
    }

    with (
        patch.object(
            collector,
            "get_accounts",
            return_value=[
                {"account_id": "123", "role_arn": "arn:role", "external_id": "ext"},
            ],
        ),
        patch.object(
            collector,
            "get_client_for_region",
            new_callable=AsyncMock,
            return_value=mock_ce,
        ),
        patch(
            "src.collectors.cost_collector.cache_set_json",
            new_callable=AsyncMock,
            return_value=True,
        ) as mock_cache,
    ):
        await collector.run()
        assert mock_cache.call_count >= 1
