"""
Testes básicos para o sistema de logger
"""

from pathlib import Path
from unittest.mock import Mock

from src.logger import setup_logger


class TestLogger:
    """Testes para o sistema de logging"""

    def _create_mock_config(self):
        """Cria um objeto mock para config com logs_dir"""
        mock_config = Mock()
        mock_config.logs_dir = Path("data/logs")
        return mock_config

    def test_logger_setup(self) -> None:
        """Testa se o logger é configurado corretamente"""
        mock_config = self._create_mock_config()
        logger = setup_logger(name="doctoralia-scraper", config=mock_config)
        assert logger is not None
        assert logger.name == "doctoralia-scraper"

    def test_logger_with_custom_name(self) -> None:
        """Testa logger com nome customizado"""
        custom_name = "test-logger"
        mock_config = self._create_mock_config()
        logger = setup_logger(name=custom_name, config=mock_config)
        assert logger is not None
        assert logger.name == custom_name

    def test_logger_levels(self) -> None:
        """Testa se o logger responde aos diferentes níveis"""
        mock_config = self._create_mock_config()
        logger = setup_logger(name="doctoralia-scraper", config=mock_config)

        # Testa se os métodos de logging existem
        assert hasattr(logger, "info")
        assert hasattr(logger, "error")
        assert hasattr(logger, "warning")
        assert hasattr(logger, "debug")

        # Testa se são callable
        assert callable(logger.info)
        assert callable(logger.error)
        assert callable(logger.warning)
        assert callable(logger.debug)

    def test_logger_message_formatting(self) -> None:
        """Testa se o logger aceita diferentes tipos de mensagens"""
        mock_config = self._create_mock_config()
        logger = setup_logger(name="doctoralia-scraper", config=mock_config)

        # Testa com string simples
        try:
            logger.info("Teste de mensagem simples")
            logger.error("Teste de erro")
            logger.warning("Teste de warning")
        except Exception as e:
            assert False, f"Logger falhou com mensagem simples: {e}"

        # Testa com formatação
        try:
            logger.info("Teste com parâmetro: %s", "valor")
            logger.info(f"Teste com f-string: {'valor'}")
        except Exception as e:
            assert False, f"Logger falhou com formatação: {e}"


def test_logger_falls_back_to_console_when_log_file_is_not_writable(
    tmp_path, monkeypatch
):
    """Um arquivo de log sem permissão não deve impedir a inicialização."""
    import logging
    from datetime import datetime

    import src.logger as logger_module

    file_handler_type = logging.FileHandler

    def deny(*_args, **_kwargs):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(logger_module.logging, "FileHandler", deny)
    config = Mock()
    config.logs_dir = tmp_path

    logger = setup_logger(name="unwritable-log-test", config=config)

    assert not any(isinstance(h, file_handler_type) for h in logger.handlers)
    assert any(isinstance(h, logging.StreamHandler) for h in logger.handlers)
    expected = tmp_path / f"unwritable-log-test_{datetime.now():%Y%m}.log"
    assert not expected.exists()


def test_json_formatter_includes_context_and_exception():
    import json
    import logging
    import sys

    from src.logger import JSONFormatter

    try:
        raise ValueError("boom")
    except ValueError:
        record = logging.LogRecord(
            "t", logging.ERROR, __file__, 1, "msg", None, sys.exc_info()
        )
    record.context = {"job": "1"}
    entry = json.loads(JSONFormatter().format(record))
    assert entry["context"] == {"job": "1"}
    assert "ValueError" in entry["exception"]


def test_setup_logger_structured_and_verbose(tmp_path):
    from types import SimpleNamespace

    from src.logger import JSONFormatter, setup_logger

    logger = setup_logger(
        "structured-test",
        SimpleNamespace(logs_dir=tmp_path),
        verbose=True,
        structured=True,
    )
    formatters = [type(handler.formatter) for handler in logger.handlers]
    assert JSONFormatter in formatters
    logger.handlers.clear()
