import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

from app.utils.logger import get_logger, request_id

logger = get_logger("request")

# Paths to exclude from logging (sensitive endpoints)
EXCLUDED_PATHS = {
    "/auth/google/callback",  # Contains sensitive OAuth state/code parameters
}


async def logger_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    new_request_id = uuid.uuid4().hex[:8]
    token = request_id.set(new_request_id)
    start_time = time.perf_counter()

    try:
        response = await call_next(request)

        # Skip logging for sensitive endpoints
        if request.url.path in EXCLUDED_PATHS:
            return response

        duration_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        logger.info(
            f"{request.method} | "
            f"{request.url.path} | "
            f"status={response.status_code} | "
            f"duration={duration_ms}ms"
        )

        return response

    finally:
        request_id.reset(token)
