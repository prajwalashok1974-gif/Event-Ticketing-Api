import pytest

from app.core.config import settings
from app.main import app


class CounterRedis:
    def __init__(self):
        self.counts = {}

    async def eval(self, _script, _number_of_keys, key, _window):
        assert _script and _number_of_keys == 1 and _window > 0
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key]

    async def aclose(self):
        return None


@pytest.mark.asyncio
async def test_excess_requests_return_429_and_retry_after(client, monkeypatch):
    monkeypatch.setattr(settings, "rate_limit_bypass", False)
    monkeypatch.setattr(settings, "rate_limit_requests", 1)
    monkeypatch.setattr(settings, "rate_limit_window_seconds", 60)
    monkeypatch.setattr(app.state, "redis", CounterRedis())

    assert (await client.get("/events")).status_code == 200
    limited = await client.get("/events")
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) > 0