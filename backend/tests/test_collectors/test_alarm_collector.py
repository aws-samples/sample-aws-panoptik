"""Tests for alarm collector: DescribeAlarms mocking, result parsing."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.collectors.alarm_collector import AlarmCollector, _parse_alarm


def test_parse_alarm_basic() -> None:
    """Test parsing a CloudWatch alarm."""
    raw = {
        "AlarmName": "HighCPU",
        "AlarmArn": "arn:aws:cloudwatch:us-east-1:123456789012:alarm:HighCPU",
        "StateValue": "ALARM",
        "AlarmDescription": "CPU too high",
        "Namespace": "AWS/EC2",
        "MetricName": "CPUUtilization",
        "Threshold": 90.0,
        "ComparisonOperator": "GreaterThanThreshold",
        "EvaluationPeriods": 2,
        "ActionsEnabled": True,
        "Dimensions": [{"Name": "InstanceId", "Value": "i-0abc123"}],
    }

    alarm = _parse_alarm(raw, "us-east-1", "123456789012")

    assert alarm.alarm_name == "HighCPU"
    assert alarm.state == "ALARM"
    assert alarm.severity == "critical"
    assert alarm.resource_id == "i-0abc123"
    assert alarm.namespace == "AWS/EC2"
    assert alarm.threshold == 90.0


def test_parse_alarm_ok_state() -> None:
    """Test parsing an alarm in OK state."""
    raw = {
        "AlarmName": "LowCPU",
        "AlarmArn": "arn:aws:cloudwatch:us-east-1:123456789012:alarm:LowCPU",
        "StateValue": "OK",
        "Dimensions": [],
    }

    alarm = _parse_alarm(raw, "us-east-1", "123456789012")
    assert alarm.severity == "ok"
    assert alarm.resource_id == ""


@pytest.mark.asyncio
async def test_collect_region(mock_boto3_cloudwatch: MagicMock) -> None:
    """Test collecting alarms from a region."""
    collector = AlarmCollector()
    alarms = await collector.collect_region(
        mock_boto3_cloudwatch, "us-east-1", "123456789012"
    )

    assert len(alarms) == 1
    assert alarms[0].alarm_name == "HighCPU"
    assert alarms[0].state == "ALARM"


@pytest.mark.asyncio
async def test_run_stores_in_cache(
    mock_boto3_cloudwatch: MagicMock,
) -> None:
    """Test that run() stores alarm results in Redis cache."""
    collector = AlarmCollector()

    with (
        patch.object(
            collector, "get_accounts",
            return_value=[{
                "account_id": "123456789012",
                "role_arn": "arn:aws:iam::123456789012:role/Test",
                "external_id": "ext-id",
            }],
        ),
        patch.object(
            collector, "get_regions", return_value=["us-east-1"],
        ),
        patch.object(
            collector, "get_client_for_region",
            return_value=mock_boto3_cloudwatch,
        ),
        patch("src.collectors.alarm_collector.cache_set_json", new_callable=AsyncMock) as mock_cache,
    ):
        await collector.run()

    assert mock_cache.call_count >= 1
    call_args = mock_cache.call_args_list[0]
    assert "alarms:123456789012:us-east-1" == call_args[0][0]
