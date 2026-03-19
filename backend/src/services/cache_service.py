"""Redis async connection and cache operations."""

from __future__ import annotations

import logging

import redis.asyncio as aioredis

from src.config import settings

logger = logging.getLogger(__name__)

_redis_client: aioredis.Redis | None = None


async def get_redis_client() -> aioredis.Redis | None:
    """Get or create the Redis async client."""
    global _redis_client  # noqa: PLW0603
    if _redis_client is None:
        try:
            _redis_client = aioredis.from_url(  # type: ignore[no-untyped-call]
                settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=2,
            )
            await _redis_client.ping()
            logger.info("Redis connection established")
        except Exception:
            logger.warning("Failed to connect to Redis", exc_info=True)
            _redis_client = None
    return _redis_client


async def close_redis() -> None:
    """Close the Redis connection."""
    global _redis_client  # noqa: PLW0603
    if _redis_client is not None:
        await _redis_client.close()
        _redis_client = None
        logger.info("Redis connection closed")


async def check_redis_health() -> bool:
    """Check if Redis is reachable."""
    try:
        client = await get_redis_client()
        if client is None:
            return False
        await client.ping()
        return True
    except Exception:
        return False


async def cache_get(key: str) -> str | None:
    """Get a value from Redis cache."""
    client = await get_redis_client()
    if client is None:
        return None
    try:
        result = await client.get(key)
        return str(result) if result is not None else None
    except Exception:
        logger.warning("Redis GET failed for key=%s", key, exc_info=True)
        return None


async def cache_set(key: str, value: str, ttl: int = 300) -> bool:
    """Set a value in Redis cache with TTL (default 5 min)."""
    client = await get_redis_client()
    if client is None:
        return False
    try:
        await client.set(key, value, ex=ttl)
        return True
    except Exception:
        logger.warning("Redis SET failed for key=%s", key, exc_info=True)
        return False


async def cache_delete(key: str) -> bool:
    """Delete a key from Redis cache."""
    client = await get_redis_client()
    if client is None:
        return False
    try:
        await client.delete(key)
        return True
    except Exception:
        logger.warning("Redis DELETE failed for key=%s", key, exc_info=True)
        return False


async def cache_get_json(key: str) -> dict[str, object] | list[object] | None:
    """Get a JSON-deserialized value from Redis cache."""
    import json
    from typing import cast

    raw = await cache_get(key)
    if raw is None:
        return None
    try:
        result = json.loads(raw)
        return cast(dict[str, object] | list[object], result)
    except (json.JSONDecodeError, TypeError):
        logger.warning("Failed to decode JSON for key=%s", key)
        return None


async def cache_set_json(key: str, value: object, ttl: int = 300) -> bool:
    """Set a JSON-serialized value in Redis cache with TTL."""
    import json

    try:
        serialized = json.dumps(value, default=str)
        return await cache_set(key, serialized, ttl=ttl)
    except (TypeError, ValueError):
        logger.warning("Failed to serialize JSON for key=%s", key)
        return False


async def cache_zadd(key: str, mapping: dict[str, float]) -> bool:
    """Add members to a Redis Sorted Set (D1: incidents:index)."""
    client = await get_redis_client()
    if client is None:
        return False
    try:
        await client.zadd(key, mapping)
        return True
    except Exception:
        logger.warning("Redis ZADD failed for key=%s", key, exc_info=True)
        return False


async def cache_zrangebyscore(
    key: str, min_score: float = float("-inf"), max_score: float = float("+inf"),
) -> list[str]:
    """Get members from a Redis Sorted Set by score range (D1)."""
    client = await get_redis_client()
    if client is None:
        return []
    try:
        result = await client.zrangebyscore(key, min_score, max_score)
        return [str(m) for m in result]
    except Exception:
        logger.warning("Redis ZRANGEBYSCORE failed for key=%s", key, exc_info=True)
        return []


async def cache_zrem(key: str, *members: str) -> bool:
    """Remove members from a Redis Sorted Set."""
    client = await get_redis_client()
    if client is None:
        return False
    try:
        await client.zrem(key, *members)
        return True
    except Exception:
        logger.warning("Redis ZREM failed for key=%s", key, exc_info=True)
        return False
