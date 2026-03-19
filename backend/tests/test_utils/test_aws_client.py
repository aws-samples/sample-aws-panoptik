"""Tests for AWS client factory: STS AssumeRole, credential caching, refresh."""

import time
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

from src.utils.aws_client import (
    _credential_cache,
    check_aws_credentials_health,
    clear_credential_cache,
    get_credentials,
)


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    """Clear credential cache before each test."""
    clear_credential_cache()


@pytest.mark.asyncio
async def test_get_credentials_calls_assume_role(mock_boto3_sts: MagicMock) -> None:
    """Test that get_credentials calls STS AssumeRole."""
    with patch("src.utils.aws_client.boto3") as mock_boto3:
        mock_boto3.client.return_value = mock_boto3_sts
        creds = await get_credentials(
            "123456789012",
            "arn:aws:iam::123456789012:role/TestRole",
            "test-external-id",
        )

    assert creds["AccessKeyId"] == "ASIATEST123"
    assert creds["SecretAccessKey"] == "testsecretkey"
    assert creds["SessionToken"] == "testsessiontoken"


@pytest.mark.asyncio
async def test_credential_caching_reuses_valid_credentials(
    mock_boto3_sts: MagicMock,
) -> None:
    """Test that valid cached credentials are reused."""
    with patch("src.utils.aws_client.boto3") as mock_boto3:
        mock_boto3.client.return_value = mock_boto3_sts

        # First call
        creds1 = await get_credentials(
            "123456789012",
            "arn:aws:iam::123456789012:role/TestRole",
            "test-external-id",
        )
        # Second call should use cache
        creds2 = await get_credentials(
            "123456789012",
            "arn:aws:iam::123456789012:role/TestRole",
            "test-external-id",
        )

    assert creds1 == creds2
    # STS should only be called once
    assert mock_boto3_sts.assume_role.call_count == 1


@pytest.mark.asyncio
async def test_credential_refresh_when_near_expiry(
    mock_boto3_sts: MagicMock,
) -> None:
    """Test that credentials near expiry trigger a refresh."""
    with patch("src.utils.aws_client.boto3") as mock_boto3:
        mock_boto3.client.return_value = mock_boto3_sts

        # First call
        await get_credentials(
            "123456789012",
            "arn:aws:iam::123456789012:role/TestRole",
            "test-external-id",
        )

        # Manually set expiry to near-now
        _credential_cache["123456789012"]["expiry"] = time.time() + 60

        # Second call should refresh
        await get_credentials(
            "123456789012",
            "arn:aws:iam::123456789012:role/TestRole",
            "test-external-id",
        )

    assert mock_boto3_sts.assume_role.call_count == 2


@pytest.mark.asyncio
async def test_get_credentials_handles_assume_role_error() -> None:
    """Test that AssumeRole errors propagate."""
    mock_sts = MagicMock()
    mock_sts.assume_role.side_effect = Exception("AccessDenied")

    with patch("src.utils.aws_client.boto3") as mock_boto3:
        mock_boto3.client.return_value = mock_sts
        with pytest.raises(Exception, match="AccessDenied"):
            await get_credentials(
                "123456789012",
                "arn:aws:iam::123456789012:role/BadRole",
                "test-external-id",
            )


@pytest.mark.asyncio
async def test_check_aws_credentials_health_success(
    mock_boto3_sts: MagicMock,
) -> None:
    """Test AWS health check returns True when credentials are valid."""
    with patch("src.utils.aws_client.boto3") as mock_boto3:
        mock_boto3.client.return_value = mock_boto3_sts
        result = await check_aws_credentials_health()

    assert result is True


@pytest.mark.asyncio
async def test_check_aws_credentials_health_failure() -> None:
    """Test AWS health check returns False when credentials fail."""
    with patch("src.utils.aws_client.boto3") as mock_boto3:
        mock_boto3.client.side_effect = Exception("NoCredentials")
        result = await check_aws_credentials_health()

    assert result is False
