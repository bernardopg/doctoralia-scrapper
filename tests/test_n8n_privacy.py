"""Privacy helpers read the saved config first and the environment second."""

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from src.integrations.n8n import privacy


def _config(**overrides):
    values = {
        "mask_pii": True,
        "require_tls_callbacks": True,
        "id_salt": "config-salt",
        "job_result_ttl": 120,
        "rate_limit_requests": 7,
        "rate_limit_window": 30,
        "allowed_callback_domains": [],
    }
    values.update(overrides)
    return SimpleNamespace(**values)


@pytest.fixture
def config(monkeypatch):
    def use(value):
        monkeypatch.setattr(privacy, "_load_privacy_config", lambda: value)

    return use


def test_loader_returns_none_when_config_fails():
    with patch("src.config.settings.AppConfig.load", side_effect=RuntimeError("x")):
        assert privacy._load_privacy_config() is None


def test_values_come_from_config_then_environment(config, monkeypatch):
    config(_config())
    assert privacy._get_bool("MASK_PII", False) is True
    assert privacy._get_str("ID_SALT", "d") == "config-salt"
    assert privacy._get_int("JOB_RESULT_TTL", 1) == 120
    assert privacy.hash_sensitive_id("x") == privacy.hash_sensitive_id("x")

    config(None)
    monkeypatch.setenv("MASK_PII", "false")
    monkeypatch.setenv("ID_SALT", "env-salt")
    monkeypatch.setenv("JOB_RESULT_TTL", "90")
    monkeypatch.setenv("ALLOWED_CALLBACK_DOMAINS", "n8n.test, ,hooks.test")
    assert privacy._get_bool("MASK_PII", True) is False
    assert privacy._get_str("ID_SALT", "d") == "env-salt"
    assert privacy._get_int("JOB_RESULT_TTL", 1) == 90
    assert privacy._get_allowed_domains() == ["n8n.test", "hooks.test"]

    config(_config(id_salt=""))
    assert privacy._get_str("ID_SALT", "d") == "env-salt"
    assert privacy._get_bool("OTHER_FLAG", False) is False


def test_masking_can_be_disabled(config):
    config(_config(mask_pii=False))
    review = {"author_name": "Ana Souza", "comment": "ana@example.com"}
    doctor = {"extra": {"phone": "11 99999-0000"}}
    assert privacy.mask_pii("ana@example.com") == "ana@example.com"
    assert privacy.sanitize_review(review) is review
    assert privacy.sanitize_doctor_data(doctor) is doctor


def test_masking_hides_names_and_contacts(config):
    config(_config())
    assert privacy.sanitize_review({"author_name": "Ana"})["author_name"] == "***"
    doctor = privacy.sanitize_doctor_data(
        {"name": "Dra", "extra": {"email": "dra@example.com", "rating": 5}}
    )
    assert "dra@example.com" not in doctor["extra"]["email"]
    assert doctor["extra"]["rating"] == 5
    assert privacy.sanitize_doctor_data({"name": "Dra"}) == {"name": "Dra"}


def test_retention_and_rate_limits_use_config(config):
    config(_config())
    redis_conn = MagicMock()
    privacy.apply_data_retention(redis_conn, "job-1")
    redis_conn.expire.assert_any_call("rq:job:job-1", 120)

    limiter = privacy.RateLimiter(MagicMock())
    assert (limiter.max_requests, limiter.window) == (7, 30)
    limiter.redis.get.return_value = None
    assert limiter.get_remaining("client") == 7


def test_callback_and_robots_checks(config):
    config(_config(require_tls_callbacks=False, allowed_callback_domains=["n8n.test"]))
    assert privacy.validate_callback_url("http://n8n.test/hook") is True
    assert privacy.validate_callback_url("http://evil.test/hook") is False
    assert privacy.check_robots_txt("https://www.doctoralia.com.br/x") is True
    assert privacy.check_robots_txt("https://example.test/x") is True
