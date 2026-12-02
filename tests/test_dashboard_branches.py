"""Branches of the dashboard wiring, auth blueprint and service helpers."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
import requests

from src.dashboard import DashboardApp
from src.dashboard.auth import _validate_redirect_target
from tests.test_dashboard_additional import build_dashboard


class FakeResponse:
    def __init__(self, status_code=200, payload=None, json_error=False, http=False):
        self.status_code = status_code
        self._payload = payload or {}
        self._json_error = json_error
        self._http = http
        self.text = "plain body"

    def raise_for_status(self):
        if self._http:
            raise requests.exceptions.HTTPError("500 Server Error")

    def json(self):
        if self._json_error:
            raise ValueError("not json")
        return self._payload


def test_redirect_targets_only_resolve_known_pages(tmp_path):
    dashboard = build_dashboard(tmp_path)
    with dashboard.app.test_request_context():
        for rejected in ["", "/a\x01", " /x", "/\\evil.com", "http://e.com", "x"]:
            assert _validate_redirect_target(rejected) is None
        assert _validate_redirect_target("/unknown") is None
        for page in [
            "/settings",
            "/profiles",
            "/responses",
            "/me",
            "/history",
            "/notifications/telegram/schedule",
            "/health-check",
        ]:
            assert _validate_redirect_target(page) == page


def test_login_page_redirects_when_disabled_or_already_signed_in(tmp_path):
    dashboard = build_dashboard(tmp_path)
    client = dashboard.app.test_client()
    dashboard.svc.get_dashboard_auth_state = lambda: SimpleNamespace(enabled=False)
    assert client.get("/login").headers["Location"].endswith("/")

    dashboard.svc.get_dashboard_auth_state = lambda: SimpleNamespace(enabled=True)
    dashboard.svc.is_authenticated = lambda _cfg: True
    assert client.get("/login?next=/settings").headers["Location"] == "/settings"
    assert client.get("/login").headers["Location"] == "/"


def test_auth_api_reports_unavailable_api_and_flattens_errors(tmp_path):
    dashboard = build_dashboard(tmp_path)
    client = dashboard.app.test_client()
    dashboard.svc.request_api_with_status = lambda *_a, **_k: (None, None)
    assert client.post("/api/auth/login", json={}).status_code == 503
    assert client.post("/api/auth/change-password", json={}).status_code == 503

    dashboard.svc.request_api_with_status = lambda *_a, **_k: (
        {"error": {"message": "Senha fraca"}},
        400,
    )
    response = client.post("/api/auth/change-password", json={})
    assert response.status_code == 400
    assert response.get_json()["error"] == "Senha fraca"

    dashboard.svc.request_api_with_status = lambda *_a, **_k: (
        {"error": {"message": ""}},
        400,
    )
    response = client.post("/api/auth/change-password", json={})
    assert response.get_json()["error"] == {"message": ""}


def test_dashboard_without_loadable_config(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    with (
        patch("src.dashboard.app.AppConfig.load", side_effect=RuntimeError("x")),
        patch("src.dashboard.services.AppConfig.load", side_effect=RuntimeError("x")),
    ):
        dashboard = DashboardApp(logger=MagicMock())
        assert dashboard.config is None
        assert dashboard._get_data_directory() == Path("data")
        assert dashboard._get_runtime_config() is None
        assert dashboard.svc._get_runtime_config() is None
        assert dashboard.svc.get_data_directory() == Path("data")


def test_forced_auth_guards_static_csrf_and_redirects(tmp_path):
    dashboard = build_dashboard(tmp_path)
    dashboard.app.config.update({"AUTH_FORCE_ENABLED": True})
    client = dashboard.app.test_client()

    assert client.get("/static/styles.css").status_code == 200
    assert client.post("/api/scrape", json={}).status_code == 403
    login_post = client.post("/login", data={})
    assert login_post.status_code == 302
    assert "/login" in login_post.headers["Location"]
    page = client.get("/settings")
    assert page.status_code == 302
    assert page.headers["Location"].endswith("/login?next=%2Fsettings")


def test_auth_flags(tmp_path):
    dashboard = build_dashboard(tmp_path)
    svc = dashboard.svc
    assert svc.is_auth_enabled({"AUTH_FORCE_DISABLED": True}) is False
    svc.get_dashboard_auth_state = lambda: SimpleNamespace(enabled=True)
    assert svc.is_auth_enabled({}) is True
    assert svc.is_authenticated({"AUTH_FORCE_DISABLED": True}) is True


def test_api_helpers_handle_http_and_transport_errors(tmp_path):
    dashboard = build_dashboard(tmp_path)
    svc = dashboard.svc
    with patch(
        "src.dashboard.services.requests.request",
        return_value=FakeResponse(http=True),
    ):
        assert svc.call_api("/v1/x") is None
    with patch(
        "src.dashboard.services.requests.request",
        return_value=FakeResponse(status_code=502, json_error=True),
    ):
        assert svc.request_api_with_status("/v1/x") == ({"error": "plain body"}, 502)
    with patch(
        "src.dashboard.services.requests.request",
        side_effect=requests.exceptions.ConnectionError("down"),
    ):
        assert svc.request_api_with_status("/v1/x") == (None, None)
        with dashboard.app.app_context():
            response, status = svc.proxy_api_response("/v1/x")
        assert status == 503

    svc.call_api = MagicMock(return_value={"ok": True})
    assert svc.get_api_statistics() == {"ok": True}
    assert svc.get_api_metrics() == {"ok": True}
    svc.call_api.assert_called_with("/v1/metrics")

    svc.call_api = MagicMock(
        side_effect=[{"success": True, "settings": {}}, {"success": False}]
    )
    assert svc.update_remote_settings({"a": 1}) is None


def test_data_helpers_degrade_on_errors(tmp_path):
    dashboard = build_dashboard(tmp_path)
    svc = dashboard.svc
    svc.stats_service = MagicMock()
    svc.stats_service.get_trend_data.side_effect = RuntimeError("x")
    svc.stats_service.get_scraper_stats.side_effect = RuntimeError("x")
    assert svc.get_trend_data()["dates"] == []
    assert svc.get_scraper_stats()["total_reviews"] == 0

    data_dir = Path(svc.get_data_directory())
    (data_dir / "20260101_000000_dra_teste.json").write_text(
        json.dumps({"doctor_name": "Dra. Teste", "summary": {"average_rating": 4.5}}),
        encoding="utf-8",
    )
    activities = svc.get_recent_activities()
    assert activities[0]["average_rating"] == 4.5

    with patch("src.dashboard.services.os.path.getmtime", side_effect=OSError("x")):
        assert svc.get_recent_activities() == []

    logs_dir = Path(svc.config.logs_dir)
    (logs_dir / "app.log").write_text("linha\n", encoding="utf-8")
    with patch("builtins.open", side_effect=OSError("locked")):
        assert svc.get_recent_logs() == ["Não foi possível ler os logs"]

    real_stat = Path.stat

    def stat(path, *args, **kwargs):
        # Only the data files vanish; Path.exists() also calls stat() before 3.14.
        if path.suffix == ".json":
            raise OSError("gone")
        return real_stat(path, *args, **kwargs)

    with patch.object(Path, "stat", stat):
        with patch("src.dashboard.services.os.path.getmtime", return_value=0):
            assert svc.get_data_files() == []

    svc.config = SimpleNamespace(data_dir=str(tmp_path / "missing"))
    assert svc.get_data_files() == []
    assert svc.get_export_data() == []


@pytest.mark.parametrize("payload", ["{broken", json.dumps([1, 2])])
def test_export_and_summary_skip_unreadable_files(tmp_path, payload):
    dashboard = build_dashboard(tmp_path)
    svc = dashboard.svc
    data_dir = Path(svc.get_data_directory())
    (data_dir / "20260101_000000_bad.json").write_text(payload, encoding="utf-8")
    svc.get_export_data()
    svc.get_report_summary()
