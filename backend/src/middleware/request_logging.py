"""Structured request logging middleware."""

import logging
import time
import uuid
from collections.abc import Callable
from typing import Any

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Log every request with structured JSON fields."""

    async def dispatch(self, request: Request, call_next: Callable[..., Any]) -> Response:
        """Log request details including timing and request ID."""
        request_id = str(uuid.uuid4())
        start_time = time.monotonic()

        # Attach request_id to request state for downstream use
        request.state.request_id = request_id

        response: Response = await call_next(request)

        duration_ms = round((time.monotonic() - start_time) * 1000, 2)

        # Build safe headers (strip Authorization)
        safe_headers = {
            k: v for k, v in request.headers.items() if k.lower() != "authorization"
        }

        logger.info(
            "Request completed",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": str(request.url.path),
                "status_code": response.status_code,
                "duration_ms": duration_ms,
                "headers": safe_headers,
            },
        )

        response.headers["X-Request-ID"] = request_id
        return response
