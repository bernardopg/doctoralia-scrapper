"""
Testes para o health checker
"""

import asyncio
import os
from unittest.mock import AsyncMock, Mock, patch

from src.health_checker import HealthChecker, HealthStatus
from tests.fixtures import MockConfig


class TestHealthChecker:
    """Testes para verificações de saúde do sistema"""

    def test_health_checker_initialization(self) -> None:
        """Testa se o health checker é inicializado corretamente"""
        config = MockConfig()
        checker = HealthChecker(config)

        assert checker is not None
        assert checker.config == config

    def test_check_memory(self) -> None:
        """Testa verificação de memória"""
        config = MockConfig()
        checker = HealthChecker(config)

        result = asyncio.run(checker.check_memory())

        assert isinstance(result, HealthStatus)
        assert result.name == "memory"
        assert result.status in ["healthy", "degraded", "unhealthy"]
        assert result.response_time_ms >= 0

    def test_check_disk_space(self) -> None:
        """Testa verificação de espaço em disco"""
        config = MockConfig()
        checker = HealthChecker(config)

        result = asyncio.run(checker.check_disk_space())

        assert isinstance(result, HealthStatus)
        assert result.name == "disk_space"
        assert result.status in ["healthy", "degraded", "unhealthy"]
        assert result.response_time_ms >= 0

    def test_check_webdriver_mock(self) -> None:
        """Testa verificação do webdriver com mock"""
        config = MockConfig()
        checker = HealthChecker(config)

        with (
            patch.dict(os.environ, {}, clear=False),
            patch("selenium.webdriver.Chrome") as mock_driver,
        ):
            os.environ.pop("SELENIUM_REMOTE_URL", None)
            mock_instance = Mock()
            mock_driver.return_value = mock_instance

            result = asyncio.run(checker.check_webdriver())

            assert isinstance(result, HealthStatus)
            assert result.name == "webdriver"
            # Em caso de sucesso no mock, deve ser healthy
            assert result.status == "healthy"
            assert result.response_time_ms >= 0

            # Verifica se o driver foi fechado
            mock_instance.quit.assert_called_once()

    def test_check_webdriver_uses_remote_grid_when_configured(self) -> None:
        """Com SELENIUM_REMOTE_URL, a sonda usa o Grid e não o Chrome local"""
        config = MockConfig()
        checker = HealthChecker(config)
        grid_url = "http://selenium:4444/wd/hub"

        with (
            patch.dict(os.environ, {"SELENIUM_REMOTE_URL": grid_url}),
            patch("selenium.webdriver.Remote") as mock_remote,
            patch("selenium.webdriver.Chrome") as mock_chrome,
        ):
            mock_instance = Mock()
            mock_remote.return_value = mock_instance

            result = asyncio.run(checker.check_webdriver())

            assert result.status == "healthy"
            assert mock_remote.call_args.kwargs["command_executor"] == grid_url
            mock_chrome.assert_not_called()
            mock_instance.quit.assert_called_once()

    def test_check_all(self) -> None:
        """Testa verificação completa de todos os componentes"""
        config = MockConfig()
        checker = HealthChecker(config)

        with patch.object(
            checker, "check_webdriver", new_callable=AsyncMock
        ) as mock_webdriver:
            mock_webdriver.return_value = HealthStatus(
                name="webdriver", status="healthy", response_time_ms=100.0
            )

            result = asyncio.run(checker.check_all())

            assert isinstance(result, dict)
            assert len(result) >= 2  # Pelo menos memory e disk_space

            for name, status in result.items():
                assert isinstance(status, HealthStatus)
                assert status.status in ["healthy", "degraded", "unhealthy"]

    def test_check_network_failure(self) -> None:
        """Testa comportamento em caso de falha de rede"""
        config = MockConfig()
        checker = HealthChecker(config)

        with patch("requests.get") as mock_get:
            mock_get.side_effect = Exception("Network error")

            result = asyncio.run(checker.check_network())

            assert isinstance(result, HealthStatus)
            assert result.name == "network"
            assert result.status == "unhealthy"
            assert "Network error" in str(result.details)


class TestHealthCheckerBranches:
    """Every outcome of each probe, with the probes' dependencies stubbed."""

    def test_check_all_reports_a_raising_probe_as_unhealthy(self) -> None:
        checker = HealthChecker(MockConfig())
        ok = HealthStatus(name="network", status="healthy", response_time_ms=1)

        async def fine(name):
            return HealthStatus(name=name, status="healthy", response_time_ms=1)

        async def boom():
            raise RuntimeError("probe failed")

        with (
            patch.object(checker, "check_webdriver", boom),
            patch.object(checker, "check_network", lambda: fine("network")),
            patch.object(checker, "check_disk_space", lambda: fine("disk_space")),
            patch.object(checker, "check_memory", lambda: fine("memory")),
        ):
            result = asyncio.run(checker.check_all())
        assert result["webdriver"].status == "unhealthy"
        assert result["webdriver"].details == "probe failed"
        assert result["network"].status == ok.status

    def test_webdriver_probe_remote_quit_error_timeout_and_failure(self) -> None:
        import src.health_checker as module

        config = MockConfig()
        config.integrations = Mock(selenium_remote_url="http://grid:4444/wd/hub")
        checker = HealthChecker(config)
        driver = Mock()
        driver.quit.side_effect = RuntimeError("already closed")
        with patch.object(module.webdriver, "Remote", return_value=driver):
            assert asyncio.run(checker.check_webdriver()).status == "healthy"

        async def timeout(awaitable, timeout):
            awaitable.cancel()
            raise asyncio.TimeoutError

        with patch.object(module.asyncio, "wait_for", timeout):
            result = asyncio.run(checker.check_webdriver())
        assert result.details == "webdriver probe timed out after 15s"

        with patch.object(
            module.webdriver, "Remote", side_effect=RuntimeError("grid down")
        ):
            result = asyncio.run(checker.check_webdriver())
        assert result.status == "unhealthy"
        assert result.details == "grid down"

    def test_network_degraded_on_http_error(self) -> None:
        checker = HealthChecker(MockConfig())
        with patch("requests.get", return_value=Mock(status_code=503)):
            result = asyncio.run(checker.check_network())
        assert result.status == "degraded"
        assert result.details == "HTTP 503"

    def test_disk_space_thresholds(self) -> None:
        checker = HealthChecker(MockConfig())
        expected = {50: "healthy", 15: "degraded", 5: "unhealthy"}
        for free, status in expected.items():
            with patch("shutil.disk_usage", return_value=(100, 100 - free, free)):
                assert asyncio.run(checker.check_disk_space()).status == status

    def test_memory_thresholds_and_error(self) -> None:
        checker = HealthChecker(MockConfig())
        for percent, status in {50: "healthy", 85: "degraded", 95: "unhealthy"}.items():
            with patch("psutil.virtual_memory", return_value=Mock(percent=percent)):
                assert asyncio.run(checker.check_memory()).status == status
        with patch("psutil.virtual_memory", side_effect=OSError("no proc")):
            result = asyncio.run(checker.check_memory())
        assert result.status == "unhealthy"
