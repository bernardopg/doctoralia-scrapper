"""Every settings validation rule reports its own error."""

import asyncio
from types import SimpleNamespace

from src.api.schemas.settings import FavoriteProfileModel
from src.api.v1.routers.settings import (
    _config_to_settings_model,
    _validate_settings,
    get_settings,
    update_settings,
)
from src.config.settings import AppConfig


def _defaults():
    return _config_to_settings_model(AppConfig())


def test_every_rule_reports_an_error():
    settings = _defaults()
    settings.scraping.timeout = 5
    settings.scraping.max_retries = 0
    settings.api.port = 80
    settings.api.workers = 0
    settings.delays.human_like_min = 5.0
    settings.telegram.token = "not-a-token"
    settings.telegram.chat_id = None
    settings.telegram.enabled = True
    settings.telegram.parse_mode = "Plain"
    settings.telegram.attachment_format = "pdf"
    settings.security.api_key = "short"
    settings.security.webhook_signing_secret = "short"
    settings.generation.mode = "bogus"
    settings.generation.openai_api_key = "not-sk"
    settings.security.openai_api_key = "not-sk"
    settings.generation.temperature = 2.0
    settings.generation.max_tokens = 10
    settings.generation.openai_model = " "
    settings.generation.gemini_model = " "
    settings.generation.claude_model = " "
    settings.integrations.selenium_remote_url = "ftp://selenium"
    settings.integrations.api_url = "not a url"
    settings.integrations.api_public_url = "ws://api"
    settings.privacy.job_result_ttl = 10
    settings.privacy.rate_limit_requests = 0
    settings.privacy.rate_limit_window = 0
    settings.integrations.redis_url = "http://redis"
    settings.privacy.allowed_callback_domains = ["https://n8n.test"]
    settings.user_profile.display_name = " "
    settings.user_profile.username = " "
    settings.urls.base_url = "doctoralia"
    settings.urls.profile_url = "file:///etc"
    settings.user_profile.favorite_profiles = [
        FavoriteProfileModel(name=" ", profile_url="https://a.test/x"),
        FavoriteProfileModel(name="B", profile_url="https://A.test/x"),
        FavoriteProfileModel(name="C", profile_url="mailto:c"),
    ]

    errors = _validate_settings(settings)["errors"]

    for fragment in [
        "Timeout",
        "max_retries",
        "API port",
        "Workers",
        "human_like_min",
        "chat_id is required",
        "Enabled Telegram",
        "parse_mode",
        "attachment_format",
        "API key must be at least",
        "Webhook signing secret",
        "Generation mode must be",
        "Generation OpenAI API key",
        "OpenAI API key must start",
        "temperature",
        "max_tokens",
        "OpenAI model",
        "Gemini model",
        "Claude model",
        "Selenium remote URL",
        "API URL must",
        "API public URL",
        "job_result_ttl",
        "rate_limit_requests",
        "rate_limit_window",
        "Base URL",
        "Profile URL",
        "Favorite profile name",
        "duplicate URLs",
        "Redis URL",
        "allowed_callback_domains",
        "Display name",
        "Username",
        "Favorite profile URL",
    ]:
        assert any(fragment in error for error in errors), fragment


def test_provider_modes_require_their_keys():
    for mode, message in [
        ("openai", "OpenAI mode requires"),
        ("gemini", "Gemini mode requires"),
        ("claude", "Claude mode requires"),
    ]:
        settings = _defaults()
        settings.generation.mode = mode
        assert message in " ".join(_validate_settings(settings)["errors"])


def test_get_and_update_report_unexpected_failures():
    broken = SimpleNamespace()
    response = asyncio.run(get_settings(config=broken))
    assert response.success is False

    settings = _defaults()
    settings.api.port = 80
    invalid = asyncio.run(update_settings(settings, config=AppConfig()))
    assert invalid.success is False
    assert "Validation failed" in invalid.message

    crashed = asyncio.run(update_settings(_defaults(), config=broken))
    assert crashed.success is False
    assert "Failed to update settings" in crashed.message
