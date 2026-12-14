import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from app.utils.logger import get_logger, request_id


logger = get_logger("request")


# Skip request logs for sensitive or routine endpoints.
EXCLUDED_PATHS = {
    "/auth/google/callback",
    "/health",
    "/healthz",
    "/ready",
}

# Skip routine CORS preflight requests.
EXCLUDED_METHODS = {
    "OPTIONS",
}


async def logger_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    """Log API requests while excluding selected paths and methods."""

    new_request_id = uuid.uuid4().hex[:8]
    token = request_id.set(new_request_id)
    start_time = time.perf_counter()

    try:
        # Process every request, including excluded requests.
        response = await call_next(request)

        # Skip logging for excluded paths and methods.
        if (
            request.url.path in EXCLUDED_PATHS
            or request.method in EXCLUDED_METHODS
        ):
            return response

        duration_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        logger.info(
            "%s | %s | status=%s | duration=%sms",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )

        return response

    finally:
        # Always restore the previous request ID context.
        request_id.reset(token)
