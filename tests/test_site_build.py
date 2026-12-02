"""Tests for the site generator (scripts/site/build.py)."""

from __future__ import annotations

import importlib.util
import json
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "site" / "build.py"

spec = importlib.util.spec_from_file_location("site_build", SCRIPT)
assert spec and spec.loader
site = importlib.util.module_from_spec(spec)
sys.modules["site_build"] = site
spec.loader.exec_module(site)


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> tuple[Path, dict]:
    out = tmp_path_factory.mktemp("site") / "out"
    summary = site.build(ROOT, out, "https://example.test")
    return out, summary


def make_project(root: Path) -> None:
    """A minimal repository the generator can build."""
    (root / "docs" / "assets" / "brand").mkdir(parents=True)
    (root / "site" / "public" / "assets").mkdir(parents=True)
    for name in ("favicon.ico", "favicon.svg", "apple-touch-icon.png", "og-image.png"):
        (root / "docs" / "assets" / "brand" / name).write_bytes(b"x")
    (root / "site" / "public" / "assets" / "site.css").write_text("body{}")
    (root / "site" / "public" / "assets" / "site.js").write_text("")
    (root / "site" / "shell.html").write_text(
        '<title>{{title}}</title><link rel="canonical" href="{{canonical}}">'
        '<a href="{{root}}index.html">home</a>{{content}}'
    )
    (root / "site" / "page.html").write_text("{{navigation}}{{body}}{{toc}}")
    (root / "site" / "landing.html").write_text("<h1>v{{version}}</h1>")
    (root / "site" / "404.html").write_text('<a href="./index.html">home</a>')
    (root / "site" / "navigation.json").write_text(
        json.dumps(
            [{"section": "Docs", "items": [{"title": "A", "url": "docs/a.html"}]}]
        )
    )
    (root / "pyproject.toml").write_text('[project]\nversion = "1.2.3"\n')
    (root / "docs" / "a.md").write_text("# Página A\n\n[b](b.md)\n")
    (root / "docs" / "b.md").write_text("# Página B\n\n[a](a.md#página-a)\n")


def test_build_renders_every_document(built: tuple[Path, dict]) -> None:
    out, summary = built
    assert summary["version"] == site.project_version(ROOT)
    for page in (
        "index.html",
        "404.html",
        "docs/Home.html",
        "docs/automation.html",
        "docs/brand.html",
        "project/README.html",
        "project/CHANGELOG.html",
    ):
        assert (out / page).is_file(), page
    assert not (out / "docs" / "_Sidebar.html").exists()
    assert (out / ".htaccess").is_file()
    assert (out / "favicon.ico").is_file()


def test_navigation_lists_only_existing_pages() -> None:
    navigation = json.loads((ROOT / "site" / "navigation.json").read_text("utf-8"))
    pages = set(site.collect_sources(ROOT).markdown.values())
    listed = {item["url"] for section in navigation for item in section["items"]}
    assert listed <= pages
    documents = {page for page in pages if page.startswith("docs/")}
    assert documents <= listed, f"docs outside the menu: {sorted(documents - listed)}"


def test_links_between_documents_are_rewritten(built: tuple[Path, dict]) -> None:
    out, _summary = built
    home = (out / "docs" / "Home.html").read_text("utf-8")
    assert 'href="quickstart.html"' in home
    assert ".md" not in " ".join(
        value
        for _name, value in site.ATTRIBUTE_RE.findall(home)
        if "github.com" not in value
    )
    readme = (out / "project" / "README.html").read_text("utf-8")
    assert 'href="../docs/quickstart.html"' in readme
    assert 'src="../docs/assets/brand/banner.png"' in readme
    assert f'href="{site.GITHUB_BLOB}/LICENSE"' in readme


def test_pages_carry_metadata_and_relative_assets(built: tuple[Path, dict]) -> None:
    out, _summary = built
    index = (out / "index.html").read_text("utf-8")
    assert '<link rel="canonical" href="https://example.test/">' in index
    assert 'content="https://example.test/assets/brand/og-image.png"' in index
    assert 'href="./assets/site.css?v=' in index
    page = (out / "docs" / "api.html").read_text("utf-8")
    assert '<link rel="canonical" href="https://example.test/docs/api.html">' in page
    assert 'href="../assets/site.css?v=' in page
    assert 'aria-current="page"' in page
    not_found = (out / "404.html").read_text("utf-8")
    assert 'href="/assets/site.css?v=' in not_found
    assert 'href="./' not in not_found


def test_search_index_sitemap_and_media_kit(built: tuple[Path, dict]) -> None:
    out, _summary = built
    index = json.loads((out / "search-index.json").read_text("utf-8"))
    urls = {entry["url"] for entry in index}
    assert "docs/automation.html" in urls
    assert all(entry["title"] and entry["text"] for entry in index)
    sitemap = (out / "sitemap.xml").read_text("utf-8")
    assert "<loc>https://example.test/</loc>" in sitemap
    assert "404.html" not in sitemap
    assert (
        "Sitemap: https://example.test/sitemap.xml" in (out / "robots.txt").read_text()
    )
    with zipfile.ZipFile(out / site.MEDIA_KIT) as archive:
        names = archive.namelist()
    assert "doctoralia-scrapper-media-kit/logo.svg" in names
    assert "doctoralia-scrapper-media-kit/icons/pulse.svg" in names


def test_code_blocks_are_highlighted_and_headings_anchored(tmp_path: Path) -> None:
    make_project(tmp_path)
    source = tmp_path / "docs" / "a.md"
    source.write_text(
        "# Título\n\n## Seção Única\n\n## Seção Única\n\n```python\nprint('x')\n```\n\n| a |\n|---|\n| 1 |\n"
    )
    sources = site.collect_sources(tmp_path)
    page = site.render_markdown(source, "docs/a.html", sources, tmp_path)
    assert page.title == "Título"
    assert [anchor for _level, anchor, _text in page.headings] == [
        "seção-única",
        "seção-única-1",
    ]
    assert '<pre class="code" data-lang="python">' in page.body
    assert '<div class="table-wrap"><table>' in page.body


def test_broken_internal_link_fails_the_build(tmp_path: Path) -> None:
    make_project(tmp_path)
    (tmp_path / "docs" / "b.md").write_text("# B\n\n[sumiu](missing.md)\n")
    with pytest.raises(site.BuildError, match="missing.md"):
        site.build(tmp_path, tmp_path / "out", "https://example.test")


def test_navigation_to_a_missing_page_fails_the_build(tmp_path: Path) -> None:
    make_project(tmp_path)
    (tmp_path / "site" / "navigation.json").write_text(
        json.dumps(
            [{"section": "Docs", "items": [{"title": "X", "url": "docs/x.html"}]}]
        )
    )
    with pytest.raises(site.BuildError, match="docs/x.html"):
        site.build(tmp_path, tmp_path / "out", "https://example.test")


def test_unknown_placeholder_fails_the_build(tmp_path: Path) -> None:
    make_project(tmp_path)
    (tmp_path / "site" / "landing.html").write_text("{{nope}}")
    with pytest.raises(site.BuildError, match="nope"):
        site.build(tmp_path, tmp_path / "out", "https://example.test")


def test_minimal_project_builds(tmp_path: Path) -> None:
    make_project(tmp_path)
    summary = site.build(tmp_path, tmp_path / "out", "https://example.test/")
    assert summary["version"] == "1.2.3"
    page = (tmp_path / "out" / "docs" / "a.html").read_text("utf-8")
    assert 'href="b.html"' in page
    assert "<h1>v1.2.3</h1>" in (tmp_path / "out" / "index.html").read_text("utf-8")


def test_main_reports_build_errors(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    make_project(tmp_path)
    (tmp_path / "docs" / "b.md").write_text("[x](gone.md)\n")
    monkeypatch.setattr(site, "ROOT", tmp_path)
    assert site.main(["--out", str(tmp_path / "out")]) == 1
