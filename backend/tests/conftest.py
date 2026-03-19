"""Test fixtures for the backend."""

from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from src.main import app
from src.models.account import MonitoredAccount


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP client for testing FastAPI endpoints."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def mock_redis_healthy() -> AsyncMock:
    """Mock Redis that reports healthy."""
    mock = AsyncMock()
    mock.ping.return_value = True
    return mock


@pytest.fixture
def mock_redis_unavailable() -> None:
    """Mock Redis that is unavailable (returns None client)."""
    return None


@pytest.fixture
def sample_account_config() -> list[MonitoredAccount]:
    """Test account configuration."""
    return [
        MonitoredAccount(
            account_id="123456789012",
            name="Test Account",
            role_arn="arn:aws:iam::123456789012:role/TestRole",
            external_id="test-external-id",
            enabled=True,
        ),
    ]


@pytest.fixture
def sample_resource_data() -> list[dict[str, object]]:
    """Sample resource data as stored in Redis."""
    return [
        {
            "resource_id": "i-0abc123",
            "resource_type": "AWS::EC2::Instance",
            "region": "us-east-1",
            "account_id": "123456789012",
            "name": "test-instance",
            "service": "EC2",
            "status": "active",
            "tags": {"Name": "test-instance"},
        },
        {
            "resource_id": "bucket-1",
            "resource_type": "AWS::S3::Bucket",
            "region": "us-east-1",
            "account_id": "123456789012",
            "name": "my-bucket",
            "service": "S3",
            "status": "active",
            "tags": {},
        },
    ]


@pytest.fixture
def sample_alarm_data() -> list[dict[str, object]]:
    """Sample alarm data as stored in Redis."""
    return [
        {
            "alarm_name": "HighCPU",
            "alarm_arn": "arn:aws:cloudwatch:us-east-1:123456789012:alarm:HighCPU",
            "state": "ALARM",
            "severity": "critical",
            "resource_id": "i-0abc123",
            "region": "us-east-1",
            "account_id": "123456789012",
        },
    ]


@pytest.fixture
def sample_region_summaries() -> list[dict[str, object]]:
    """Sample region summary data as stored in Redis."""
    return [
        {
            "region": "us-east-1",
            "name": "N. Virginia",
            "latitude": 38.95,
            "longitude": -77.45,
            "resource_count": 2,
            "health_status": "healthy",
            "top_services": [
                {"service_name": "EC2", "resource_count": 1, "health_status": "healthy"},
                {"service_name": "S3", "resource_count": 1, "health_status": "healthy"},
            ],
        },
    ]


@pytest.fixture
def mock_boto3_sts() -> MagicMock:
    """Mocked STS client returning test credentials."""
    from datetime import datetime, timezone

    mock_sts = MagicMock()
    mock_sts.assume_role.return_value = {
        "Credentials": {
            "AccessKeyId": "ASIATEST123",
            "SecretAccessKey": "testsecretkey",
            "SessionToken": "testsessiontoken",
            "Expiration": datetime(2099, 1, 1, tzinfo=timezone.utc),
        }
    }
    mock_sts.get_caller_identity.return_value = {
        "UserId": "AIDATEST",
        "Account": "123456789012",
        "Arn": "arn:aws:iam::123456789012:user/test",
    }
    return mock_sts


@pytest.fixture
def mock_boto3_config() -> MagicMock:
    """Mocked AWS Config client returning paginated resources."""
    import json

    mock_config = MagicMock()
    mock_config.select_resource_config.return_value = {
        "Results": [
            json.dumps({
                "resourceId": "i-0abc123",
                "resourceType": "AWS::EC2::Instance",
                "resourceName": "test-instance",
                "awsRegion": "us-east-1",
                "accountId": "123456789012",
                "arn": "arn:aws:ec2:us-east-1:123456789012:instance/i-0abc123",
                "configuration": "{}",
                "tags": [{"key": "Name", "value": "test-instance"}],
            }),
        ],
    }
    return mock_config


@pytest.fixture
def mock_boto3_cloudwatch() -> MagicMock:
    """Mocked CloudWatch client returning alarm data."""
    mock_cw = MagicMock()
    mock_cw.describe_alarms.return_value = {
        "MetricAlarms": [
            {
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
            },
        ],
    }
    return mock_cw
