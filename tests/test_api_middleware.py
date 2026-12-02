"""Rate limiting, request headers and the API-wide exception handlers."""

from types import SimpleNamespace
from unittest.mock import patch

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from src.api.v1 import middleware


class CountingRedis:
    def __init__(self):
        self.counts = {}
        self.expired = []

    def incr(self, key):
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key]

    def expire(self, key, seconds):
        self.expired.append((key, seconds))


def _config(requests=2, window=60):
    return SimpleNamespace(
        privacy=SimpleNamespace(rate_limit_requests=requests, rate_limit_window=window),
        integrations=SimpleNamespace(redis_url="redis://localhost:6379/0"),
    )


@pytest.fixture
def api():
    app = FastAPI()
    middleware.register_api_middleware(app)

    @app.get("/v1/items")
    async def items():
        return {"ok": True}

    @app.get("/v1/health")
    async def health():
        raise HTTPException(status_code=404, detail="Nothing here")

    @app.get("/v1/crash")
    async def crash():
        raise RuntimeError("secret detail")

    return TestClient(app, raise_server_exceptions=False)


def test_rate_limit_counts_and_rejects(api, monkeypatch):
    # pytest re-sets this variable for the call phase; the limiter skips tests.
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    store = CountingRedis()
    with (
        patch.object(middleware, "load_config", return_value=_config()),
        patch.object(middleware.redis.Redis, "from_url", return_value=store),
    ):
        first = api.get("/v1/items")
        api.get("/v1/items")
        blocked = api.get("/v1/items")

    assert first.headers["X-RateLimit-Remaining"] == "1"
    assert len(store.expired) == 1
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) >= 1
    assert blocked.json()["error"]["code"] == "RATE_LIMITED"
    assert all(":ip:testclient:" in key for key in store.counts)


def test_rate_limit_identifiers_and_disabled_limits(api, monkeypatch):
    # pytest re-sets this variable for the call phase; the limiter skips tests.
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    store = CountingRedis()
    with (
        patch.object(middleware, "load_config", return_value=_config(requests=0)),
        patch.object(middleware.redis.Redis, "from_url", return_value=store),
    ):
        assert "X-RateLimit-Remaining" not in api.get("/v1/items").headers
    assert store.counts == {}

    with (
        patch.object(middleware, "load_config", return_value=_config(requests=50)),
        patch.object(middleware.redis.Redis, "from_url", return_value=store),
    ):
        api.get("/v1/items", headers={"X-API-Key": "anything"})
        api.get("/v1/items", headers={"X-Forwarded-For": "8.8.8.8, 10.0.0.1"})
        api.get("/v1/items", headers={"X-Forwarded-For": "10.0.0.5"})
    identifiers = {
        key.split(":")[-3] + ":" + key.split(":")[-2] for key in store.counts
    }
    assert identifiers == {"key:supplied", "ip:8.8.8.8"}


def test_unhandled_errors_are_counted_and_hidden_outside_debug(api, monkeypatch):
    # pytest re-sets this variable for the call phase; the limiter skips tests.
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    with (
        patch.object(middleware, "load_config", return_value=_config(requests=0)),
        patch.object(middleware, "is_debug_enabled", return_value=False),
    ):
        response = api.get("/v1/crash")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "INTERNAL_ERROR"
    assert "secret detail" not in response.text


def test_exempt_paths_and_test_runs_skip_the_limiter(api, monkeypatch):
    with patch.object(middleware, "load_config") as load_config:
        response = api.get("/v1/items")
        assert response.status_code == 200
        monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
        health = api.get("/v1/health")
    load_config.assert_not_called()
    assert health.status_code == 404
    assert health.json()["error"]["message"] == "Nothing here"
