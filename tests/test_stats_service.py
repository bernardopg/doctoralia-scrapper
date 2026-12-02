"""StatsService over snapshot files, including unreadable and partial ones."""

import json

from src.services.stats import StatsService


def _write(path, payload):
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_missing_directory_returns_empty_results(tmp_path):
    service = StatsService(tmp_path / "missing")
    assert service.get_scraper_stats()["total_scraped_doctors"] == 0
    assert service.get_trend_data() == {"dates": [], "reviews": [], "scrapes": []}


def test_stats_and_trends_skip_bad_files(tmp_path):
    _write(
        tmp_path / "a.json",
        {
            "reviews": [{"rating": 5}, {"rating": 3}, {"rating": None}],
            "extraction_timestamp": "2026-11-01T10:00:00",
        },
    )
    _write(tmp_path / "b.json", {"reviews": [], "scraped_at": "not-a-date"})
    _write(tmp_path / "c.json", {"reviews": [], "summary": {"average_rating": 4.0}})
    (tmp_path / "broken.json").write_text("{", encoding="utf-8")

    service = StatsService(tmp_path)
    stats = service.get_scraper_stats()
    assert stats["total_scraped_doctors"] == 3
    assert stats["last_scrape_time"] == "2026-11-01T10:00:00"
    assert stats["platform_stats"]["doctoralia"]["doctors"] == 3

    trends = service.get_trend_data()
    assert "2026-11-01" in trends["dates"]


def test_trends_keep_only_the_latest_days(tmp_path):
    for day in range(1, 6):
        _write(
            tmp_path / f"{day}.json",
            {"reviews": [{}], "scraped_at": f"2026-11-0{day}T10:00:00"},
        )
    trends = StatsService(tmp_path).get_trend_data(max_days=2)
    assert trends["dates"] == ["2026-11-04", "2026-11-05"]
