"""Tests for FinOps service."""

from unittest.mock import AsyncMock, patch

import pytest

from src.models.account import MonitoredAccount
from src.services.finops_service import FinOpsService


def _sample_recommendations() -> list[dict[str, object]]:
    return [
        {
            "id": "rec-001",
            "type": "right-sizing",
            "resource_id": "i-0abc123",
            "resource_arn": "arn:aws:ec2:us-east-1:123:instance/i-0abc123",
            "resource_type": "EC2 Instance",
            "region": "us-east-1",
            "current_cost": 140.0,
            "estimated_savings": 70.0,
            "risk_level": "low",
            "recommended_action": "Downsize",
            "current_config": {"instance_type": "m5.xlarge"},
            "recommended_config": {"instance_type": "m5.large"},
            "source": "compute-optimizer",
            "account_id": "123456789012",
            "dismissed": False,
            "created_at": "2026-03-11T00:00:00Z",
        },
        {
            "id": "rec-002",
            "type": "idle",
            "resource_id": "i-0def456",
            "resource_arn": "",
            "resource_type": "EC2 Instance",
            "region": "us-west-2",
            "current_cost": 50.0,
            "estimated_savings": 50.0,
            "risk_level": "medium",
            "recommended_action": "Terminate idle instance",
            "current_config": {},
            "recommended_config": {},
            "source": "trusted-advisor",
            "account_id": "123456789012",
            "dismissed": False,
            "created_at": "2026-03-11T00:00:00Z",
        },
        {
            "id": "rec-003",
            "type": "ri-sp",
            "resource_id": "123456789012",
            "resource_arn": "",
            "resource_type": "Savings Plans Coverage",
            "region": "global",
            "current_cost": 200.0,
            "estimated_savings": 40.0,
            "risk_level": "low",
            "recommended_action": "Purchase Savings Plans",
            "current_config": {"coverage_percentage": 50},
            "recommended_config": {"target_coverage_percentage": 80},
            "source": "cost-explorer",
            "account_id": "123456789012",
            "dismissed": False,
            "created_at": "2026-03-11T00:00:00Z",
        },
    ]


def _mock_accounts() -> list[MonitoredAccount]:
    return [
        MonitoredAccount(
            account_id="123456789012",
            name="Test",
            role_arn="arn:aws:iam::123:role/Test",
            external_id="ext",
            enabled=True,
        ),
    ]


@pytest.mark.asyncio
async def test_get_recommendations_returns_all() -> None:
    """All non-dismissed recs are returned."""
    svc = FinOpsService()
    recs = _sample_recommendations()

    with (
        patch(
            "src.services.finops_service.get_enabled_accounts",
            return_value=_mock_accounts(),
        ),
        patch(
            "src.services.finops_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=recs,
        ),
        patch.object(svc, "_get_dismissed_ids", new_callable=AsyncMock, return_value=set()),
    ):
        result = await svc.get_recommendations()

    assert result.total == 3
    assert len(result.recommendations) == 3


@pytest.mark.asyncio
async def test_get_recommendations_filters_by_type() -> None:
    """Filter by type=idle returns only idle recs."""
    svc = FinOpsService()
    recs = _sample_recommendations()

    with (
        patch(
            "src.services.finops_service.get_enabled_accounts",
            return_value=_mock_accounts(),
        ),
        patch(
            "src.services.finops_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=recs,
        ),
        patch.object(svc, "_get_dismissed_ids", new_callable=AsyncMock, return_value=set()),
    ):
        result = await svc.get_recommendations(type_filter="idle")

    assert result.filtered_total == 1
    assert result.recommendations[0].type.value == "idle"


@pytest.mark.asyncio
async def test_get_recommendations_sorts_by_savings_desc() -> None:
    """Default sort is by savings descending."""
    svc = FinOpsService()
    recs = _sample_recommendations()

    with (
        patch(
            "src.services.finops_service.get_enabled_accounts",
            return_value=_mock_accounts(),
        ),
        patch(
            "src.services.finops_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=recs,
        ),
        patch.object(svc, "_get_dismissed_ids", new_callable=AsyncMock, return_value=set()),
    ):
        result = await svc.get_recommendations(sort_by="savings", sort_order="desc")

    savings = [r.estimated_savings for r in result.recommendations]
    assert savings == sorted(savings, reverse=True)


@pytest.mark.asyncio
async def test_get_recommendations_excludes_dismissed() -> None:
    """Dismissed recs are excluded from the list."""
    svc = FinOpsService()
    recs = _sample_recommendations()

    with (
        patch(
            "src.services.finops_service.get_enabled_accounts",
            return_value=_mock_accounts(),
        ),
        patch(
            "src.services.finops_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=recs,
        ),
        patch.object(
            svc,
            "_get_dismissed_ids",
            new_callable=AsyncMock,
            return_value={"rec-001"},
        ),
    ):
        result = await svc.get_recommendations()

    assert result.total == 2
    ids = {r.id for r in result.recommendations}
    assert "rec-001" not in ids


@pytest.mark.asyncio
async def test_get_recommendations_min_savings() -> None:
    """Filter by min_savings."""
    svc = FinOpsService()
    recs = _sample_recommendations()

    with (
        patch(
            "src.services.finops_service.get_enabled_accounts",
            return_value=_mock_accounts(),
        ),
        patch(
            "src.services.finops_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=recs,
        ),
        patch.object(svc, "_get_dismissed_ids", new_callable=AsyncMock, return_value=set()),
    ):
        result = await svc.get_recommendations(min_savings=60.0)

    assert result.filtered_total == 1
    assert result.recommendations[0].estimated_savings == 70.0


@pytest.mark.asyncio
async def test_get_summary_aggregates() -> None:
    """Summary aggregates totals and breaks down by type."""
    svc = FinOpsService()
    recs = _sample_recommendations()

    with (
        patch(
            "src.services.finops_service.get_enabled_accounts",
            return_value=_mock_accounts(),
        ),
        patch(
            "src.services.finops_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=recs,
        ),
        patch.object(svc, "_get_dismissed_ids", new_callable=AsyncMock, return_value=set()),
    ):
        result = await svc.get_summary()

    assert result.total_potential_savings == 160.0  # 70 + 50 + 40
    assert result.recommendation_count == 3
    assert len(result.by_type) == 3


@pytest.mark.asyncio
async def test_get_summary_with_dismissed() -> None:
    """Dismissed recs count as realized savings."""
    svc = FinOpsService()
    recs = _sample_recommendations()

    with (
        patch(
            "src.services.finops_service.get_enabled_accounts",
            return_value=_mock_accounts(),
        ),
        patch(
            "src.services.finops_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=recs,
        ),
        patch.object(
            svc,
            "_get_dismissed_ids",
            new_callable=AsyncMock,
            return_value={"rec-001"},
        ),
    ):
        result = await svc.get_summary()

    assert result.realized_savings == 70.0
    assert result.total_potential_savings == 90.0  # 50 + 40


@pytest.mark.asyncio
async def test_get_summary_empty_cache() -> None:
    """Summary returns zeros when cache is empty."""
    svc = FinOpsService()

    with (
        patch(
            "src.services.finops_service.get_enabled_accounts",
            return_value=_mock_accounts(),
        ),
        patch(
            "src.services.finops_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=None,
        ),
        patch.object(svc, "_get_dismissed_ids", new_callable=AsyncMock, return_value=set()),
    ):
        result = await svc.get_summary()

    assert result.total_potential_savings == 0.0
    assert result.recommendation_count == 0


@pytest.mark.asyncio
async def test_dismiss_recommendation_calls_hset() -> None:
    """Dismiss calls hset with NO TTL on Redis."""
    svc = FinOpsService()
    mock_client = AsyncMock()

    with patch(
        "src.services.finops_service.get_redis_client",
        new_callable=AsyncMock,
        return_value=mock_client,
    ):
        result = await svc.dismiss_recommendation("rec-001", "123456789012")

    assert result.dismissed is True
    mock_client.hset.assert_called_once()
    call_args = mock_client.hset.call_args
    assert call_args[0][0] == "finops:dismissed:123456789012"
    assert call_args[0][1] == "rec-001"


@pytest.mark.asyncio
async def test_get_recommendation_detail() -> None:
    """Detail returns a single rec by ID."""
    svc = FinOpsService()
    recs = _sample_recommendations()

    with (
        patch(
            "src.services.finops_service.get_enabled_accounts",
            return_value=_mock_accounts(),
        ),
        patch(
            "src.services.finops_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=recs,
        ),
    ):
        result = await svc.get_recommendation_detail("rec-002")

    assert result is not None
    assert result.id == "rec-002"
    assert result.type.value == "idle"


@pytest.mark.asyncio
async def test_get_recommendation_detail_not_found() -> None:
    """Detail returns None for missing ID."""
    svc = FinOpsService()

    with (
        patch(
            "src.services.finops_service.get_enabled_accounts",
            return_value=_mock_accounts(),
        ),
        patch(
            "src.services.finops_service.cache_get_json",
            new_callable=AsyncMock,
            return_value=[],
        ),
    ):
        result = await svc.get_recommendation_detail("rec-missing")

    assert result is None
