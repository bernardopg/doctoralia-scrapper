"""Retry, rate limit and fallback branches of the Telegram notifier."""

from pathlib import Path
from unittest.mock import patch

import requests

from tests.test_telegram_notifier_additional import DummyResponse, build_notifier

POST = "src.telegram_notifier.requests.post"
SLEEP = "src.telegram_notifier.time.sleep"


def test_html_and_plain_parse_modes(tmp_path):
    notifier, _ = build_notifier(tmp_path, parse_mode="HTML")
    assert notifier._sanitize_markdown("") == ""
    assert notifier._sanitize_markdown("<b>", parse_mode="HTML") == "<b>"
    with patch(POST, return_value=DummyResponse()) as post:
        assert notifier.send_message("<b>x</b>") is True
        assert post.call_args.kwargs["data"]["text"] == "&lt;b&gt;x&lt;/b&gt;"


def test_send_message_retries_until_attempts_run_out(tmp_path):
    notifier, _ = build_notifier(tmp_path)
    limited = DummyResponse(status_code=429, headers={"Retry-After": "0"})
    with patch(POST, return_value=limited), patch(SLEEP):
        assert notifier.send_message("Oi", retry_count=2) is False

    with patch(POST, side_effect=requests.Timeout("slow")), patch(SLEEP) as sleep:
        assert notifier.send_message("Oi", retry_count=2) is False
    sleep.assert_called_once_with(1)

    with (
        patch(POST, side_effect=requests.ConnectionError("down")),
        patch(SLEEP),
    ):
        assert notifier.send_message("Oi", retry_count=2) is False


def test_send_document_branches(tmp_path):
    document = tmp_path / "respostas.txt"
    document.write_text("conteúdo", encoding="utf-8")

    disabled, _ = build_notifier(tmp_path, enabled=False)
    assert disabled.send_document(document) is False

    notifier, _ = build_notifier(tmp_path, parse_mode="HTML")
    limited = DummyResponse(status_code=429, headers={"Retry-After": "0"})
    with patch(POST, return_value=limited), patch(SLEEP):
        assert notifier.send_document(document, "<i>x</i>", retry_count=2) is False

    with patch(POST, return_value=DummyResponse(status_code=500, text="boom")):
        assert notifier.send_document(document, "x") is False

    with patch(POST, side_effect=requests.Timeout("slow")), patch(SLEEP):
        assert notifier.send_document(document, "x", retry_count=2) is False

    with patch(POST, side_effect=requests.ConnectionError("down")), patch(SLEEP):
        assert notifier.send_document(document, "x", retry_count=2) is False

    with patch(POST, side_effect=ValueError("odd")):
        assert notifier.send_document(document, "x") is False


def test_attachment_dates_failures_and_auto_attach(tmp_path):
    notifier, _ = build_notifier(tmp_path, attachment_format="txt")
    path = notifier._create_attachment_file(
        [{"author": "Ana", "comment": "Boa", "response": "Obrigada", "date": "xT"}]
    )
    assert path is not None and "xT" in Path(path).read_text(encoding="utf-8")

    with patch("builtins.open", side_effect=OSError("read-only")):
        assert notifier._create_attachment_file([{"response": "x"}]) is None

    notifier.config.telegram.attach_responses_auto = True
    with patch.object(notifier, "send_document", return_value=True) as send:
        assert notifier.send_responses_generated([{"response": "x"}]) is True
    send.assert_called_once()


def test_connection_and_config_validation_edges(tmp_path):
    notifier, _ = build_notifier(tmp_path)
    with patch(
        "src.telegram_notifier.requests.get", side_effect=ValueError("bad json")
    ):
        assert notifier.test_connection() is False

    notifier.config.telegram.token = ""
    notifier.config.telegram.chat_id = ""
    issues = notifier.validate_config()["issues"]
    assert "Token do bot não configurado" in issues
    assert "Chat ID não configurado" in issues


def test_server_errors_cycle_attachments_and_disabled_connection(tmp_path):
    notifier, _ = build_notifier(tmp_path, attach_responses_auto=True)
    with patch(POST, return_value=DummyResponse(status_code=502, text="bad gateway")):
        assert notifier.send_message("Oi") is False

    with patch.object(notifier, "send_document", return_value=True) as send:
        assert notifier.send_generation_cycle_success([{"response": "x"}]) is True
    send.assert_called_once()

    disabled, _ = build_notifier(tmp_path, enabled=False)
    assert disabled.test_connection() is False
