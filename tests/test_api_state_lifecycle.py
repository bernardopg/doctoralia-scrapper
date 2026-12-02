"""API process state: debug flag, scheduler singleton, metrics and lifespan."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.api.v1 import _state as state
from src.api.v1 import main


@pytest.fixture
def clean_state(monkeypatch):
    monkeypatch.setattr(state, "_telegram_schedule_service", None)
    monkeypatch.setattr(state, "_telegram_schedule_service_url", None)
    monkeypatch.setattr(state, "_metrics_store_cache", None)
    monkeypatch.setattr(state, "_metrics_store_cache_url", None)


def test_debug_falls_back_to_environment(monkeypatch):
    monkeypatch.setenv("DEBUG", "yes")
    with patch.object(state, "load_config", side_effect=RuntimeError):
        assert state.is_debug_enabled() is True
    monkeypatch.setenv("DEBUG", "0")
    with patch.object(state, "load_config", side_effect=RuntimeError):
        assert state.is_debug_enabled() is False


def test_metrics_store_absent_without_redis_url(clean_state):
    config = SimpleNamespace(integrations=SimpleNamespace(redis_url=""))
    with patch.object(state, "load_config", return_value=config):
        assert state.get_metrics_store() is None
        assert state.read_metrics_snapshot() == (state.empty_metrics_snapshot(), False)


def test_scheduler_switch(monkeypatch):
    monkeypatch.setenv("DISABLE_NOTIFICATION_SCHEDULER", "on")
    assert state.should_disable_notification_scheduler() is True
    monkeypatch.setenv("DISABLE_NOTIFICATION_SCHEDULER", "")
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    assert state.should_disable_notification_scheduler() is False


def test_schedule_service_singleton_starts_and_stops(clean_state, monkeypatch):
    config = SimpleNamespace(integrations=SimpleNamespace(redis_url="redis://r/0"))
    service = MagicMock()
    monkeypatch.setenv("DISABLE_NOTIFICATION_SCHEDULER", "")
    monkeypatch.delenv("PYTEST_CURRENT_TEST", raising=False)
    with (
        patch.object(state, "load_config", return_value=config),
        patch.object(state, "TelegramScheduleService", return_value=service) as cls,
    ):
        assert state.get_telegram_schedule_service(start_runner=True) is service
        assert state.get_telegram_schedule_service() is service
    cls.assert_called_once()
    service.start.assert_called_once()
    state.stop_telegram_schedule_service()
    service.stop.assert_called_once()


def test_stop_without_service_is_a_no_op(clean_state):
    state.stop_telegram_schedule_service()


def test_lifespan_starts_and_disposes(monkeypatch):
    engine = MagicMock()
    engine.dispose = AsyncMock()
    monkeypatch.setattr(state, "should_disable_notification_scheduler", lambda: False)
    get_service = MagicMock()
    stop_service = MagicMock()
    monkeypatch.setattr(state, "get_telegram_schedule_service", get_service)
    monkeypatch.setattr(state, "stop_telegram_schedule_service", stop_service)
    monkeypatch.setattr(main, "get_engine", lambda: engine)

    async def run():
        async with main.lifespan(main.app):
            pass

    asyncio.run(run())
    get_service.assert_called_once_with(start_runner=True)
    engine.dispose.assert_awaited_once()
    stop_service.assert_called_once()


def test_lifespan_skips_scheduler_and_missing_engine(monkeypatch):
    monkeypatch.setattr(state, "should_disable_notification_scheduler", lambda: True)
    get_service = MagicMock()
    monkeypatch.setattr(state, "get_telegram_schedule_service", get_service)
    monkeypatch.setattr(state, "stop_telegram_schedule_service", MagicMock())
    monkeypatch.setattr(main, "get_engine", lambda: None)

    async def run():
        async with main.lifespan(main.app):
            pass

    asyncio.run(run())
    get_service.assert_not_called()


def test_metrics_store_uses_environment_when_config_fails(clean_state, monkeypatch):
    monkeypatch.setenv("REDIS_URL", "redis://env-redis:6379/2")
    with (
        patch.object(state, "load_config", side_effect=RuntimeError),
        patch.object(state.RedisAPIMetricsStore, "from_url") as from_url,
    ):
        state.get_metrics_store()
    assert from_url.call_args.args[0] == "redis://env-redis:6379/2"


def test_mask_secret_keeps_empty_values():
    assert state.mask_secret("") == ""
    assert state.mask_secret(None) is None
    assert state.mask_secret("abc").endswith("set")
