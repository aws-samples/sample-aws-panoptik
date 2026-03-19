"""Tests for security collector: Security Hub + GuardDuty mocking."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.collectors.security_collector import (
    SecurityCollector,
    _parse_guardduty_finding,
    _parse_securityhub_finding,
)


def test_parse_securityhub_finding_basic() -> None:
    """Test parsing a Security Hub finding."""
    raw = {
        "Id": "arn:aws:securityhub:us-east-1:123:finding/abc",
        "Title": "S3 bucket public",
        "Description": "An S3 bucket is publicly accessible",
        "Severity": {"Label": "HIGH"},
        "Workflow": {"Status": "NEW"},
        "Resources": [
            {"Id": "arn:aws:s3:::my-bucket", "Type": "AwsS3Bucket"}
        ],
        "Region": "us-east-1",
        "AwsAccountId": "123456789012",
        "CreatedAt": "2026-01-01T00:00:00Z",
        "UpdatedAt": "2026-01-01T00:00:00Z",
        "Compliance": {"Status": "FAILED"},
        "Remediation": {"Recommendation": {"Text": "Block public access"}},
    }

    finding = _parse_securityhub_finding(raw)

    assert finding.finding_id == "arn:aws:securityhub:us-east-1:123:finding/abc"
    assert finding.source == "SecurityHub"
    assert finding.severity == "HIGH"
    assert finding.resource_arn == "arn:aws:s3:::my-bucket"
    assert finding.compliance_status == "FAILED"
    assert finding.recommendation == "Block public access"


def test_parse_securityhub_finding_no_resources() -> None:
    """Test parsing finding with no resources."""
    raw = {
        "Id": "finding-1",
        "Title": "Test",
        "Description": "Test finding",
        "Severity": {"Label": "LOW"},
        "Workflow": {"Status": "NEW"},
        "Resources": [],
        "Region": "us-east-1",
        "AwsAccountId": "123",
        "CreatedAt": "",
        "UpdatedAt": "",
    }

    finding = _parse_securityhub_finding(raw)
    assert finding.resource_arn is None
    assert finding.severity == "LOW"


def test_parse_guardduty_finding_basic() -> None:
    """Test parsing a GuardDuty finding."""
    raw = {
        "Id": "gd-finding-1",
        "Title": "Unusual API call",
        "Description": "An unusual API call was detected",
        "Severity": 8.5,
        "Resource": {
            "ResourceType": "Instance",
            "InstanceDetails": {
                "Arn": "arn:aws:ec2:us-east-1:123:instance/i-abc",
            },
        },
        "CreatedAt": "2026-01-01T00:00:00Z",
        "UpdatedAt": "2026-01-01T00:00:00Z",
    }

    finding = _parse_guardduty_finding(raw, "us-east-1", "123")

    assert finding.source == "GuardDuty"
    assert finding.severity == "CRITICAL"
    assert finding.resource_arn == "arn:aws:ec2:us-east-1:123:instance/i-abc"


def test_parse_guardduty_severity_levels() -> None:
    """Test GuardDuty severity mapping."""
    low = _parse_guardduty_finding(
        {"Id": "1", "Title": "", "Description": "", "Severity": 2,
         "Resource": {}, "CreatedAt": "", "UpdatedAt": ""},
        "us-east-1", "123"
    )
    assert low.severity == "LOW"

    medium = _parse_guardduty_finding(
        {"Id": "2", "Title": "", "Description": "", "Severity": 5,
         "Resource": {}, "CreatedAt": "", "UpdatedAt": ""},
        "us-east-1", "123"
    )
    assert medium.severity == "MEDIUM"


@pytest.mark.asyncio
async def test_run_collects_and_caches() -> None:
    """Test that run() collects from both sources and caches results."""
    collector = SecurityCollector()

    mock_sh_client = MagicMock()
    mock_sh_client.get_findings.return_value = {
        "Findings": [
            {
                "Id": "sh-1",
                "Title": "Test",
                "Description": "Desc",
                "Severity": {"Label": "HIGH"},
                "Workflow": {"Status": "NEW"},
                "Resources": [],
                "Region": "us-east-1",
                "AwsAccountId": "123",
                "CreatedAt": "",
                "UpdatedAt": "",
            }
        ]
    }

    mock_gd_client = MagicMock()
    mock_gd_client.list_detectors.return_value = {"DetectorIds": ["det-1"]}
    mock_gd_client.list_findings.return_value = {"FindingIds": ["gd-1"]}
    mock_gd_client.get_findings.return_value = {
        "Findings": [
            {
                "Id": "gd-1",
                "Title": "GD Finding",
                "Description": "GD Desc",
                "Severity": 7,
                "Resource": {},
                "CreatedAt": "",
                "UpdatedAt": "",
            }
        ]
    }

    async def mock_get_client(
        service: str, account_id: str, region: str, role_arn: str, external_id: str
    ) -> MagicMock:
        if service == "securityhub":
            return mock_sh_client
        return mock_gd_client

    with (
        patch.object(
            collector, "get_accounts",
            return_value=[{
                "account_id": "123",
                "role_arn": "arn:aws:iam::123:role/Test",
                "external_id": "ext-id",
            }],
        ),
        patch.object(collector, "get_regions", return_value=["us-east-1"]),
        patch.object(collector, "get_client_for_region", side_effect=mock_get_client),
        patch(
            "src.collectors.security_collector.cache_set_json",
            new_callable=AsyncMock,
        ) as mock_cache,
    ):
        await collector.run()

    # Should cache findings for the region
    assert mock_cache.call_count >= 1
    first_call_key = mock_cache.call_args_list[0][0][0]
    assert "security:findings:123:us-east-1" == first_call_key


@pytest.mark.asyncio
async def test_securityhub_access_denied_graceful() -> None:
    """Test that Security Hub AccessDeniedException is handled gracefully."""
    collector = SecurityCollector()

    from botocore.exceptions import ClientError

    error_response = {"Error": {"Code": "AccessDeniedException", "Message": "Denied"}}

    async def mock_get_client(*_args: object, **_kwargs: object) -> MagicMock:
        raise ClientError(error_response, "GetFindings")

    with (
        patch.object(
            collector, "get_accounts",
            return_value=[{"account_id": "123", "role_arn": "", "external_id": ""}],
        ),
        patch.object(collector, "get_regions", return_value=["us-east-1"]),
        patch.object(collector, "get_client_for_region", side_effect=mock_get_client),
        patch(
            "src.collectors.security_collector.cache_set_json",
            new_callable=AsyncMock,
        ) as mock_cache,
    ):
        await collector.run()

    # Should not cache anything when access denied
    assert mock_cache.call_count == 0
