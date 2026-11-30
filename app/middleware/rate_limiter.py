import time

from fastapi import Request
from fastapi.responses import JSONResponse, Response
from redis.exceptions import RedisError
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

from app.core.config import settings

RATE_LIMIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return count
"""


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(
        self,
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        if settings.rate_limit_bypass or settings.redis_url is None:
            return await call_next(request)

        redis_client = getattr(request.app.state, "redis", None)
        if redis_client is None:
            return JSONResponse(
                status_code=503,
                content={"detail": "Rate limiting service is unavailable."},
            )

        now = int(time.time())
        window = settings.rate_limit_window_seconds
        window_start = now - (now % window)
        retry_after = window - (now % window)
        client_ip = request.client.host if request.client else "unknown"
        key = f"rate-limit:{client_ip}:{window_start}"

        try:
            request_count = await redis_client.eval(RATE_LIMIT_SCRIPT, 1, key, window)
        except RedisError:
            return JSONResponse(
                status_code=503,
                content={"detail": "Rate limiting service is unavailable."},
            )

        if request_count > settings.rate_limit_requests:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests."},
                headers={"Retry-After": str(retry_after)},
            )

        return await call_next(request)