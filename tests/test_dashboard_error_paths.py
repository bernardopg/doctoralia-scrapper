"""Every dashboard API route turns a backend failure into a JSON error."""

import json

import pytest

from tests.test_dashboard_additional import build_dashboard

KEEP = {
    "error_response",
    "error_payload",
    "log_exception",
    "is_auth_enabled",
    "is_authenticated",
    "is_csrf_valid",
    "csrf_token",
    "get_dashboard_auth_state",
    "get_api_docs_url",
}
# These routes only call helpers that already swallow their own errors.
NO_FAILURE_PATH = {"/api/health", "/api/auth/session", "/api/auth/logout"}
BACKENDS = ("workspace_service", "stats_service", "quality_analyzer")
BODY = {
    "profile_url": "https://www.doctoralia.com.br/medico/teste",
    "url": "https://www.doctoralia.com.br/medico/teste",
    "review_id": "r1",
    "comment": "Comentário fictício",
    "response": "Resposta fictícia",
    "text": "Resposta fictícia",
    "name": "Perfil",
    "filename": "snapshot.json",
    "profile_id": "p1",
    "generated_response": "Resposta fictícia",
}


class PendingDraftConflict(RuntimeError):
    """Same name as the store's conflict error, which the routes special-case."""


class Raiser:
    def __init__(self, exc):
        self._exc = exc

    def __getattr__(self, name):
        def fail(*_args, **_kwargs):
            raise self._exc

        return fail


FAILURES = [
    FileNotFoundError("missing"),
    json.JSONDecodeError("bad", "{", 0),
    OSError("disk"),
    RuntimeError("boom"),
    PendingDraftConflict("conflict"),
    ValueError("bad value"),
    TypeError("bad type"),
]


def _api_requests(app):
    adapter = app.url_map.bind("localhost")
    for rule in app.url_map.iter_rules():
        if not rule.rule.startswith("/api/") or rule.rule in NO_FAILURE_PATH:
            continue
        values = {arg: "1" for arg in rule.arguments}
        path = adapter.build(rule.endpoint, values)
        for method in sorted((rule.methods or set()) - {"HEAD", "OPTIONS"}):
            yield method, path


@pytest.mark.parametrize("failure", FAILURES, ids=lambda exc: type(exc).__name__)
def test_api_routes_report_backend_failures_as_json(tmp_path, failure):
    dashboard = build_dashboard(tmp_path)
    svc = dashboard.svc
    for name in dir(type(svc)):
        if name.startswith("_") or name in KEEP:
            continue
        if callable(getattr(svc, name)):
            setattr(svc, name, getattr(Raiser(failure), name))
    for backend in BACKENDS:
        setattr(svc, backend, Raiser(failure))

    client = dashboard.app.test_client()
    for method, path in _api_requests(dashboard.app):
        response = client.open(
            path, method=method, json=BODY, query_string={"profile_id": "p1"}
        )
        if response.status_code >= 500:
            payload = response.get_json()
            assert payload and payload.get("error"), (method, path)


def test_platforms_and_generate_routes_report_failures(tmp_path, monkeypatch):
    dashboard = build_dashboard(tmp_path)
    client = dashboard.app.test_client()

    def broken():
        raise RuntimeError("factory down")

    monkeypatch.setattr(
        "src.dashboard.api_proxy.ScraperFactory.get_supported_platforms", broken
    )
    assert client.get("/api/platforms").status_code == 500

    dashboard.svc.call_api = lambda *_args, **_kwargs: None
    response = client.post("/api/generate/response", json={"comment": "Oi"})
    assert response.status_code == 503
