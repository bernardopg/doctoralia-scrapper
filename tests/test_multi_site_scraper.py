from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from selenium.common.exceptions import NoSuchElementException

from src.multi_site_scraper import (
    DoctoraliaMultiSiteScraper,
    DoctorData,
    ReviewData,
    ScraperFactory,
)
from tests.fixtures import MockConfig


def test_factory_returns_doctoralia_scraper():
    scraper = ScraperFactory.create_scraper(
        "https://www.doctoralia.com.br/medico/test", MockConfig(), MagicMock()
    )
    assert isinstance(scraper, DoctoraliaMultiSiteScraper)


def test_factory_unknown_returns_none():
    scraper = ScraperFactory.create_scraper(
        "https://www.example.com/profile", MockConfig(), MagicMock()
    )
    assert scraper is None


def test_supported_platforms():
    assert "doctoralia" in ScraperFactory.get_supported_platforms()


def test_save_data(tmp_path: Path):
    config = MockConfig()
    config.data_dir = tmp_path
    scraper = DoctoraliaMultiSiteScraper(config, MagicMock())
    doctor = DoctorData(
        name="Dra Teste",
        specialty="Ginecologia",
        location="BH",
        rating=4.5,
        total_reviews=1,
        platform="doctoralia",
        profile_url="https://www.doctoralia.com.br/test",
    )
    reviews = [
        ReviewData(
            author="Paciente",
            rating=5.0,
            comment="Excelente atendimento",
            date="2025-09-12",
            platform="doctoralia",
        )
    ]
    output_file = scraper.save_data(doctor, reviews)
    assert output_file is not None
    assert output_file.exists()
    content = output_file.read_text(encoding="utf-8")
    assert """\"doctor\": {""" in content
    assert "Excelente atendimento" in content


# --- Driver lifecycle, navigation and extraction with a simulated browser ---

PATCH = "src.multi_site_scraper"


def _scraper(tmp_path=None):
    config = MockConfig()
    if tmp_path is not None:
        config.data_dir = tmp_path
    return DoctoraliaMultiSiteScraper(config, MagicMock())


def _element(text="", attributes=None, children=None):
    element = MagicMock(text=text)
    element.get_attribute.side_effect = (attributes or {}).get
    lookup = children or {}

    def find_element(_by, selector):
        if selector in lookup:
            return lookup[selector]
        raise NoSuchElementException(selector)

    element.find_element.side_effect = find_element
    return element


def test_setup_driver_success_and_failure():
    scraper = _scraper()
    with (
        patch(f"{PATCH}.ChromeDriverManager"),
        patch(f"{PATCH}.webdriver.ChromeService"),
        patch(f"{PATCH}.webdriver.Chrome") as chrome,
    ):
        assert scraper.setup_driver() is True
    chrome.return_value.implicitly_wait.assert_called_once_with(10)

    with patch(f"{PATCH}.ChromeDriverManager", side_effect=RuntimeError("offline")):
        assert scraper.setup_driver() is False


def test_navigation_and_load_more():
    scraper = _scraper()
    assert scraper.navigate_to_page("https://x") is False
    assert scraper.click_load_more_reviews() == 0

    scraper.driver = MagicMock()
    with patch(f"{PATCH}.WebDriverWait"), patch(f"{PATCH}.time.sleep"):
        assert scraper.navigate_to_page("https://x") is True
    scraper.driver.get.side_effect = RuntimeError("dns")
    assert scraper.navigate_to_page("https://x") is False

    button = MagicMock()
    waits = [button, button, RuntimeError("gone")]

    def until(_condition):
        outcome = waits.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    with (
        patch(f"{PATCH}.WebDriverWait", return_value=MagicMock(until=until)),
        patch(f"{PATCH}.time.sleep"),
    ):
        assert scraper.click_load_more_reviews() == 2

    with patch.object(scraper, "get_load_more_selector", return_value=None):
        assert scraper.click_load_more_reviews() == 0


def test_save_failure_cleanup_and_context_manager(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    scraper = _scraper(blocker)
    doctor = DoctorData("Dra", "Clínica", "BH", 4.0, 0, "doctoralia", "https://x")
    assert scraper.save_data(doctor, []) is None

    with scraper as managed:
        managed.driver = MagicMock()
        managed.driver.quit.side_effect = RuntimeError("already closed")
    assert scraper.driver is None


class ClosingDriver:
    """Driver whose first URL read fails, as when the window closes mid-read."""

    def __init__(self):
        self.reads = 0

    def find_element(self, *_args):
        raise NoSuchElementException("none")

    @property
    def current_url(self):
        self.reads += 1
        if self.reads == 1:
            raise RuntimeError("closed")
        return "https://www.doctoralia.com.br/x"


def test_extract_doctor_info_variants():
    scraper = _scraper()
    with pytest.raises(RuntimeError):
        scraper.extract_doctor_info()

    page = _element(
        children={
            ".doctor-name h1": MagicMock(text=" Dra. Ana "),
            "[data-test-id='doctor-specialty']": MagicMock(text="Pediatria"),
            "[data-test-id='doctor-location']": MagicMock(text="BH"),
            "[data-test-id='doctor-rating']": MagicMock(text="4.8 de 5"),
        }
    )
    page.current_url = "https://www.doctoralia.com.br/ana"
    scraper.driver = page
    info = scraper.extract_doctor_info()
    assert (info.name, info.specialty, info.location, info.rating) == (
        "Dra. Ana",
        "Pediatria",
        "BH",
        4.8,
    )

    page = _element(children={"h1": MagicMock(text="Dr. Bruno")})
    page.current_url = "https://www.doctoralia.com.br/bruno"
    scraper.driver = page
    assert scraper.extract_doctor_info().rating == 0.0

    scraper.driver = ClosingDriver()
    assert scraper.extract_doctor_info().name == "Unknown"


def test_extract_reviews_variants():
    scraper = _scraper()
    assert scraper.get_platform_name() == "doctoralia"
    assert scraper.extract_reviews() == []

    full = _element(
        children={
            "[data-test-id='review-author']": MagicMock(text="Ana"),
            "[data-test-id='review-rating']": _element(
                text="", attributes={"data-rating": "5"}
            ),
            "[data-test-id='review-comment']": MagicMock(text="Ótima"),
            "[data-test-id='review-date']": MagicMock(text="1 jan"),
            "[data-test-id='doctor-reply']": MagicMock(text="Obrigada"),
        }
    )
    empty = _element(
        children={"[data-test-id='review-rating']": _element(text="sem nota")}
    )
    scraper.driver = MagicMock()
    scraper.driver.find_elements.return_value = [full, empty, _element()]
    reviews = scraper.extract_reviews()
    assert [(r.author, r.rating, r.doctor_reply) for r in reviews] == [
        ("Ana", 5.0, "Obrigada"),
        ("Anonymous", 0.0, None),
        ("Anonymous", 0.0, None),
    ]

    with patch(f"{PATCH}.ReviewData", side_effect=ValueError("bad")):
        assert scraper.extract_reviews() == []

    scraper.driver.find_elements.side_effect = RuntimeError("closed")
    assert scraper.extract_reviews() == []
