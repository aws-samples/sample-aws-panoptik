"""AWS client factory with STS AssumeRole, session caching, and credential refresh."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

import boto3

from src.config import settings

logger = logging.getLogger(__name__)

# Credential cache: account_id -> {"credentials": {...}, "expiry": float}
_credential_cache: dict[str, dict[str, Any]] = {}

# Refresh credentials 5 minutes before expiry
_REFRESH_BUFFER_SECONDS = 300


def _assume_role_sync(
    role_arn: str, external_id: str, session_name: str
) -> dict[str, Any]:
    """Synchronous STS AssumeRole call."""
    sts = boto3.client("sts", region_name=settings.aws_region)
    response = sts.assume_role(
        RoleArn=role_arn,
        ExternalId=external_id,
        RoleSessionName=session_name,
        DurationSeconds=3600,
    )
    return response["Credentials"]  # type: ignore[no-any-return]


async def get_credentials(
    account_id: str, role_arn: str, external_id: str
) -> dict[str, str] | None:
    """Get temporary credentials for an account, using cache when valid.

    Returns dict with AccessKeyId, SecretAccessKey, SessionToken,
    or None if role_arn is empty (use default credentials).
    """
    if not role_arn:
        logger.debug("No role_arn for account %s, using default credentials", account_id)
        return None

    cached = _credential_cache.get(account_id)
    if cached is not None:
        # Reuse if more than 5 minutes until expiry
        if cached["expiry"] - time.time() > _REFRESH_BUFFER_SECONDS:
            logger.debug("Using cached credentials for account %s", account_id)
            return cached["credentials"]  # type: ignore[no-any-return]
        logger.info("Credentials near expiry for account %s, refreshing", account_id)

    session_name = f"panoptik-{account_id}"
    creds = await asyncio.to_thread(
        _assume_role_sync, role_arn, external_id, session_name
    )

    # Parse expiry from the Expiration datetime
    expiry_dt = creds["Expiration"]
    expiry_ts = expiry_dt.timestamp() if hasattr(expiry_dt, "timestamp") else (
        time.time() + 3600
    )

    credential_dict: dict[str, str] = {
        "AccessKeyId": creds["AccessKeyId"],
        "SecretAccessKey": creds["SecretAccessKey"],
        "SessionToken": creds["SessionToken"],
    }

    _credential_cache[account_id] = {
        "credentials": credential_dict,
        "expiry": expiry_ts,
    }

    logger.info("Obtained fresh credentials for account %s", account_id)
    return credential_dict


def create_client_sync(
    service: str,
    region: str,
    credentials: dict[str, str],
) -> Any:
    """Create a boto3 client with temporary credentials (sync)."""
    return boto3.client(
        service,
        region_name=region,
        aws_access_key_id=credentials["AccessKeyId"],
        aws_secret_access_key=credentials["SecretAccessKey"],
        aws_session_token=credentials["SessionToken"],
    )


async def get_client(
    service: str,
    account_id: str,
    region: str,
    role_arn: str,
    external_id: str,
) -> Any:
    """Get a boto3 client for a service, handling credential management."""
    credentials = await get_credentials(account_id, role_arn, external_id)
    if credentials is None:
        # Use default session credentials (e.g. ECS task role)
        return await asyncio.to_thread(
            boto3.client, service, region_name=region
        )
    return await asyncio.to_thread(
        create_client_sync, service, region, credentials
    )


async def check_aws_credentials_health() -> bool:
    """Check if AWS credentials can be obtained (for health endpoint)."""
    try:
        sts = await asyncio.to_thread(
            boto3.client, "sts", region_name=settings.aws_region
        )
        await asyncio.to_thread(sts.get_caller_identity)
        return True
    except Exception:
        logger.debug("AWS credential health check failed", exc_info=True)
        return False


def clear_credential_cache() -> None:
    """Clear the credential cache (for testing)."""
    _credential_cache.clear()
