from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from redis.asyncio import Redis

from app.api.routes import auth, bookings, events, health
from app.core.config import settings
from app.db.session import dispose_engine
from app.middleware.rate_limiter import RateLimitMiddleware


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncGenerator[None, None]:
    application.state.redis = (
        Redis.from_url(settings.redis_url, decode_responses=True)
        if settings.redis_url
        else None
    )
    try:
        yield
    finally:
        if application.state.redis is not None:
            await application.state.redis.aclose()
        await dispose_engine()


app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(RateLimitMiddleware)
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(events.router)
app.include_router(bookings.router)