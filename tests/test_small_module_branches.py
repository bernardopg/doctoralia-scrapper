"""Edge branches of small modules: providers, helpers, migrations, templates."""

import asyncio
import importlib
import runpy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest


def test_openai_extract_text_ignores_unknown_content():
    from src.providers.openai import OpenAIProvider

    assert OpenAIProvider._extract_text({"choices": []}) == ""
    assert (
        OpenAIProvider._extract_text({"choices": [{"message": {"content": 3}}]}) == ""
    )
    assert (
        OpenAIProvider._extract_text(
            {"choices": [{"message": {"content": [{"type": "image"}]}}]}
        )
        == ""
    )


def test_get_provider_rejects_unknown_mode():
    from src.providers import ProviderError, get_provider

    with pytest.raises(ProviderError):
        get_provider("unknown", SimpleNamespace())


def test_performance_summary_without_metrics():
    from src.performance_monitor import PerformanceMonitor

    assert PerformanceMonitor().get_summary() == {"message": "No metrics collected"}


def test_models_utcnow_is_timezone_aware():
    from src.db.models import _utcnow

    assert _utcnow().tzinfo is not None


def test_draft_resolution_migration_without_source_id():
    module = importlib.import_module("src.db.migrations.versions.0006_draft_resolution")
    connection = MagicMock()
    row = SimpleNamespace(payload={"id": 7}, snapshot_id="s1")
    assert module._review_for(connection, row) is None
    connection.execute.assert_not_called()


def test_migration_env_requires_a_connection(monkeypatch):
    import alembic

    fake = SimpleNamespace(config=SimpleNamespace(attributes={}))
    monkeypatch.setattr(alembic, "context", fake, raising=False)
    path = Path("src/db/migrations/env.py")
    with pytest.raises(RuntimeError, match="existing connection"):
        runpy.run_path(str(path))


def test_normalize_empty_analysis_and_generation():
    from src.normalization import normalize_analysis, normalize_generation

    assert normalize_analysis({}) is None
    assert normalize_generation({}) is None


def test_redis_connection_falls_back_to_environment(monkeypatch):
    from src.jobs import queue

    monkeypatch.setenv("REDIS_URL", "redis://example:6379/3")
    with (
        patch("src.config.settings.AppConfig.load", side_effect=RuntimeError),
        patch("redis.Redis.from_url") as from_url,
    ):
        queue.get_redis_connection()
    from_url.assert_called_once_with("redis://example:6379/3")


def test_api_db_session_dependency_yields_the_session():
    from src.api.v1 import providers

    async def fake_sessions():
        yield "session"

    async def collect():
        return [item async for item in providers.get_db_session()]

    with patch.object(providers, "get_session", fake_sessions):
        assert asyncio.run(collect()) == ["session"]


class _FakeSession:
    def __init__(self):
        self.commit = MagicMock(side_effect=self._noop)
        self.rollback = MagicMock(side_effect=self._noop)

    @staticmethod
    async def _noop():
        return None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False


def test_db_get_session_commits_and_rolls_back():
    from src.db import base

    session = _FakeSession()

    async def commit_path():
        async for _ in base.get_session():
            pass

    async def error_path():
        generator = base.get_session()
        await generator.__anext__()
        with pytest.raises(ValueError):
            await generator.athrow(ValueError("boom"))

    with patch.object(base, "get_sessionmaker", return_value=lambda: session):
        asyncio.run(commit_path())
        asyncio.run(error_path())
    session.commit.assert_called_once()
    session.rollback.assert_called_once()


def test_dashboard_main_module_imports():
    module = importlib.import_module("src.dashboard.__main__")
    assert callable(module.start_dashboard)


def test_telegram_templates_clean_md_and_overflow_preview(tmp_path):
    from src.config.telegram_templates import TelegramTemplates, _clean_md

    assert _clean_md("") == ""
    responses = [{"author": f"A{i}", "comment": "ok"} for i in range(7)]
    assert "e mais 4" in TelegramTemplates.generation_cycle_success(responses)
    assert "e mais 2" in TelegramTemplates.responses_generated(responses)
    assert "e mais 4" in TelegramTemplates.responses_generated_with_file(
        responses, tmp_path / "out.json"
    )


def test_enhanced_scraper_protection_paths():
    from src.enhanced_scraper import EnhancedDoctoraliaScraper
    from src.error_handling import ScrapingError

    scraper = EnhancedDoctoraliaScraper.__new__(EnhancedDoctoraliaScraper)
    scraper.error_reporter = MagicMock()
    scraper.page_load_circuit = lambda func: func

    scraper._scrape_page_protected = lambda url: ["not", "a", "dict"]
    result = EnhancedDoctoraliaScraper.scrape_page_with_protection.__wrapped__(
        scraper, "https://example.com"
    )
    assert result["error"] == "Invalid data format returned"

    del scraper._scrape_page_protected
    scraper.scrape_reviews = MagicMock(return_value=None)
    with pytest.raises(ScrapingError):
        scraper._scrape_page_protected("https://example.com")
    scraper.error_reporter.report_error.assert_called_once()


def test_snapshot_import_rejects_unreadable_and_corrupt_backup(tmp_path, monkeypatch):
    from src.db import snapshot_import

    good = tmp_path / "a.json"
    good.write_text("{}")
    original = Path.read_bytes

    def broken(self):
        if self.name == "a.json":
            raise OSError("denied")
        return original(self)

    monkeypatch.setattr(Path, "read_bytes", broken)
    candidates, rejected = snapshot_import.inspect_snapshots(tmp_path)
    assert candidates == []
    assert rejected == [{"filename": "a.json", "reason": "OSError"}]
    monkeypatch.setattr(Path, "read_bytes", original)

    candidate = snapshot_import.Candidate("x.json", "0" * 64, b"data", {})
    with pytest.raises(ValueError, match="Written backup"):
        snapshot_import.backup_snapshots([candidate], tmp_path / "backup")
