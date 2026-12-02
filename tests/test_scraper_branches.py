"""Browser setup, retries, pagination and extraction branches of the scraper."""

from unittest.mock import MagicMock, patch

import pytest
from bs4 import BeautifulSoup, Tag
from selenium.common.exceptions import (
    NoSuchElementException,
    TimeoutException,
    WebDriverException,
)

from src.scraper import DoctoraliaScraper
from tests.fixtures import MockConfig

PROFILE = "https://www.doctoralia.com.br/perfil/exemplo"
SLEEP = "src.scraper.time.sleep"
WAIT = "src.scraper.WebDriverWait"


def make():
    scraper = DoctoraliaScraper(MockConfig(), MagicMock())
    scraper.rate_limiter.wait_if_needed = MagicMock()
    scraper.rate_limiter.add_delay = MagicMock()
    return scraper


def waiter(*outcomes):
    """WebDriverWait stand-in whose until() returns or raises in order.

    The last outcome repeats, since retry_on_failure calls it again.
    """
    results = list(outcomes)

    def until(_condition):
        value = results.pop(0) if len(results) > 1 else results[0]
        if isinstance(value, Exception):
            raise value
        return value

    return MagicMock(return_value=MagicMock(until=until))


def test_local_chromedriver_setup(monkeypatch):
    monkeypatch.delenv("SELENIUM_REMOTE_URL", raising=False)
    scraper = make()
    driver = MagicMock()
    with (
        patch("src.scraper.ChromeDriverManager") as manager,
        patch("src.scraper.Service") as service,
        patch("src.scraper.webdriver.Chrome", return_value=driver),
    ):
        assert scraper.setup_driver() is True
    service.assert_called_once_with(manager.return_value.install.return_value)
    driver.implicitly_wait.assert_called_once_with(10)


def test_quit_warning_delay_and_retry_helpers():
    scraper = make()
    scraper.driver = MagicMock()
    scraper.driver.quit.side_effect = WebDriverException("gone")
    scraper.safe_driver_quit()
    assert scraper.driver is None

    with patch(SLEEP) as sleep:
        scraper.add_human_delay(0.1, 0.2)
        assert sleep.call_count == 1
        failing = MagicMock(side_effect=TimeoutException("slow"))
        with pytest.raises(TimeoutException):
            scraper.retry_on_failure(failing, max_retries=2)
        assert failing.call_count == 2

    with pytest.raises(ValueError):
        scraper.retry_on_failure(MagicMock(side_effect=ValueError("bad")))

    scraper.config.scraping.max_retries = 0
    with pytest.raises(RuntimeError):
        scraper.retry_on_failure(MagicMock())


def test_doctor_name_fallbacks():
    scraper = make()
    scraper.driver = None
    with pytest.raises(RuntimeError):
        scraper.extract_doctor_name()

    scraper.driver = MagicMock()
    empty = MagicMock(text="")
    empty.get_attribute.return_value = ""
    with patch(WAIT, waiter(empty)):
        assert scraper.extract_doctor_name() is None

    span = MagicMock(text="  Dra.   Ana  ")
    blank = MagicMock(text="", **{"get_attribute.return_value": None})
    scraper.driver.find_elements.return_value = [blank, span]
    span.get_attribute.return_value = None
    with patch(WAIT, waiter(TimeoutException("slow"))), patch(SLEEP):
        assert scraper.extract_doctor_name() == "Dra. Ana"

    scraper.driver.find_elements.return_value = []
    with patch(WAIT, waiter(TimeoutException("slow"))), patch(SLEEP):
        assert scraper.extract_doctor_name() is None

    scraper.driver.find_elements.side_effect = NoSuchElementException("none")
    with patch(WAIT, waiter(TimeoutException("slow"))), patch(SLEEP):
        assert scraper.extract_doctor_name() is None

    with (
        patch(WAIT, waiter(WebDriverException("crash"))),
        patch(SLEEP),
    ):
        assert scraper.extract_doctor_name() is None


def test_doctor_name_fallback_when_driver_disappears():
    scraper = make()
    scraper.driver = MagicMock()

    calls = []

    def timeout_and_drop(_condition):
        calls.append(1)
        if len(calls) == scraper.config.scraping.max_retries:
            scraper.driver = None
        raise TimeoutException("slow")

    with (
        patch(WAIT, MagicMock(return_value=MagicMock(until=timeout_and_drop))),
        patch(SLEEP),
    ):
        assert scraper.extract_doctor_name() is None


def _button(displayed=True, text="", data_id="", test_id=""):
    button = MagicMock()
    button.is_displayed.return_value = displayed
    button.is_enabled.return_value = True
    attributes = {"textContent": text, "data-id": data_id, "data-test-id": test_id}
    button.get_attribute.side_effect = attributes.get
    return button


def test_find_load_more_button_filters_candidates():
    scraper = make()
    assert scraper._find_load_more_button(["a"]) is None

    wanted = _button(text="Veja mais opiniões")
    scraper.driver = MagicMock()
    scraper.driver.find_elements.side_effect = [
        NoSuchElementException("none"),
        [_button(displayed=False), _button(text="Agendar consulta"), wanted],
    ]
    assert scraper._find_load_more_button(["first", "second"]) is wanted

    scraper.driver.find_elements.side_effect = None
    scraper.driver.find_elements.return_value = [_button(text="Agendar")]
    assert scraper._find_load_more_button(["only"]) is None


def test_pagination_backup_failure_and_redirect_on_timeout():
    scraper = make()
    scraper.driver = MagicMock()
    scraper.driver.current_url = PROFILE
    scraper.add_human_delay = MagicMock()
    scraper._find_load_more_button = MagicMock(return_value=MagicMock())
    scraper._count_current_reviews = MagicMock(return_value=60)
    scraper._extract_all_reviews = MagicMock(side_effect=RuntimeError("redirect"))
    progress = MagicMock()
    scraper.progress_callback = progress

    calls = []

    def redirect_then_timeout(_condition):
        calls.append(1)
        if len(calls) == 1:
            return True
        scraper.driver.current_url = PROFILE + "/booking/step"
        raise TimeoutException("slow")

    with patch(WAIT, MagicMock(return_value=MagicMock(until=redirect_then_timeout))):
        clicks, backup = scraper.click_load_more_button()

    assert (clicks, backup) == (2, [])
    scraper._extract_all_reviews.assert_called_once_with(force_refresh=True)
    assert scraper._pagination_stop_reason == "load_timeout"
    progress.assert_called()


def test_extractor_error_paths_and_soup_conversion():
    scraper = make()
    assert scraper.clean_text("") == ""
    reply = BeautifulSoup(
        '<div><div data-id="doctor-answer-content"><p>Obrigada</p></div></div>',
        "html.parser",
    ).div
    assert scraper.extract_reply(reply) == "Obrigada"
    for extractor in (
        scraper.extract_rating,
        scraper.extract_date,
        scraper.extract_author_name,
        scraper.extract_comment,
        scraper.extract_reply,
    ):
        assert extractor(None) is None
    element = MagicMock()
    element.get_attribute.return_value = "texto solto <span>tag</span>"
    assert scraper._ensure_soup(element).name == "span"
    assert scraper._ensure_soup("<p>texto</p>").name == "p"
    assert scraper._ensure_soup(42) is None

    broken = MagicMock()
    broken.get_attribute.side_effect = AttributeError("stale")
    assert scraper._ensure_soup(broken) is None

    tag = BeautifulSoup("<div><p>x</p></div>", "html.parser").div
    with (
        patch.object(Tag, "find", side_effect=AttributeError("x")),
        patch.object(Tag, "select_one", side_effect=AttributeError("x")),
    ):
        assert scraper.extract_rating(tag) is None
        assert scraper.extract_author_name(tag) is None
        assert scraper.extract_comment(tag) is None
        assert scraper.extract_reply(tag) is None


def test_single_attempt_guards_and_progress(tmp_path):
    scraper = make()
    assert scraper._process_single_scrape_attempt("https://example.test", 0) is None

    scraper.setup_driver = MagicMock(return_value=True)
    with pytest.raises(RuntimeError):
        scraper._process_single_scrape_attempt(PROFILE, 0)

    def install_driver():
        scraper.driver = MagicMock(page_source="<section id='profile-reviews'>")
        scraper.driver.current_url = PROFILE
        return True

    scraper.setup_driver = MagicMock(side_effect=install_driver)
    scraper.extract_doctor_name = MagicMock(return_value=None)
    scraper.click_load_more_button = MagicMock(return_value=(0, []))
    progress = MagicMock()
    scraper.progress_callback = progress
    with patch(WAIT, waiter(True)):
        result = scraper._process_single_scrape_attempt(PROFILE, 0)

    assert result["doctor_name"] is None
    stages = [call.args[0] for call in progress.call_args_list]
    assert stages == ["page_loading", "extracting_info", "processing_reviews"]


def test_review_extraction_guards():
    scraper = make()
    assert scraper._extract_all_reviews() == []
    assert scraper._count_current_reviews() == 0
    assert scraper.save_data({}) is None

    scraper.driver = MagicMock()
    scraper.driver.current_url = PROFILE + "/booking/"
    assert scraper._extract_all_reviews() == []

    scraper.driver.current_url = PROFILE
    scraper.driver.page_source = """
        <div data-test-id="opinion-block"><p>sem comentário</p></div>
        <div data-test-id="opinion-block" data-id="7">
          <p data-test-id="opinion-comment">Excelente</p>
        </div>
    """
    with patch.object(scraper, "extract_author_name", side_effect=ValueError("x")):
        assert scraper._extract_all_reviews(force_refresh=True) == []

    scraper.driver.find_elements.return_value = [MagicMock(), MagicMock()]
    assert scraper._count_current_reviews() == 2
    scraper.driver.find_elements.side_effect = WebDriverException("gone")
    assert scraper._count_current_reviews() == 0
