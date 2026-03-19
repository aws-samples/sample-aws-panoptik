"""Health check endpoint."""

from fastapi import APIRouter

from src.models.health import HealthResponse
from src.services.cache_service import check_redis_health
from src.utils.aws_client import check_aws_credentials_health

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Check application health including Redis and AWS connectivity.

    Returns healthy if both Redis and AWS are connected, degraded if any unavailable.
    Always returns HTTP 200 so load balancers don't remove the instance.
    """
    redis_ok = await check_redis_health()
    aws_ok = await check_aws_credentials_health()

    all_ok = redis_ok and aws_ok

    return HealthResponse(
        status="healthy" if all_ok else "degraded",
        redis="connected" if redis_ok else "unavailable",
        aws="connected" if aws_ok else "unavailable",
    )
