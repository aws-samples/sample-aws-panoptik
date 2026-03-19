"""FastAPI application entry point."""

import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from src.api import api_router
from src.collectors.scheduler import start_scheduler, stop_scheduler
from src.config import settings
from src.middleware.rate_limit import limiter
from src.middleware.request_logging import RequestLoggingMiddleware
from src.middleware.security_headers import SecurityHeadersMiddleware
from src.services.cache_service import close_redis, get_redis_client
from src.utils.log_config import setup_logging

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan: startup and shutdown."""
    setup_logging()
    logger.info("Starting AWS Panoptik backend", extra={"environment": settings.environment})

    # Try to connect to Redis (non-fatal if unavailable)
    await get_redis_client()

    # Start background collection scheduler
    start_scheduler()

    yield

    # Cleanup
    stop_scheduler()
    await close_redis()
    logger.info("AWS Panoptik backend stopped")


app = FastAPI(
    title="AWS Panoptik",
    description="AWS monitoring dashboard API",
    version="0.1.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)

# Rate limiter
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]

# Middleware (order matters: last added = first executed)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["GET", "OPTIONS", "HEAD"],
    allow_headers=["Authorization", "Content-Type"],
)

# Routers
app.include_router(api_router)
