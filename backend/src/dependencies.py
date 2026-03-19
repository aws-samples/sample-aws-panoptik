"""Dependency injection for FastAPI."""

from __future__ import annotations

import redis.asyncio as aioredis

from src.config import Settings, settings
from src.services.cache_service import get_redis_client
from src.services.resource_service import ResourceService


def get_settings() -> Settings:
    """Provide application settings."""
    return settings


async def get_redis() -> aioredis.Redis | None:
    """Provide Redis client."""
    return await get_redis_client()


def get_resource_service() -> ResourceService:
    """Provide resource service."""
    return ResourceService()


def get_account_service() -> list[object]:
    """Provide account service (returns list of monitored accounts)."""
    from src.services.account_service import get_monitored_accounts

    return list(get_monitored_accounts())
