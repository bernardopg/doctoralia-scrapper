#!/usr/bin/env python3
"""Build the site published at https://doctoralia-scrapper.bebitterbebetter.com.br.

Sources: ``docs/**`` and the root guides listed in ``ROOT_DOCS`` (rendered from
Markdown), ``site/landing.html`` (the home page), ``site/navigation.json`` and
``site/public/`` (static files). Output: ``_site/`` (override with ``--out``).
The repository Markdown stays canonical; this script only renders it.

The build fails when a page links to a file that the site does not contain,
so a renamed guide cannot ship a broken link.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import shutil
import sys
import unicodedata
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote, unquote

from markdown_it import MarkdownIt
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name
from pygments.util import ClassNotFound

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_URL = "https://doctoralia-scrapper.bebitterbebetter.com.br"
REPOSITORY_URL = "https://github.com/bernardopg/doctoralia-scrapper"
GITHUB_BLOB = f"{REPOSITORY_URL}/blob/main"
SITE_NAME = "Doctoralia Scrapper"
DESCRIPTION = (
    "Coleta avaliações do Doctoralia, analisa sentimento, prepara respostas e "
    "envia relatórios no Telegram. API, dashboard, fila e Selenium em uma "
    "stack Docker."
)
# Root guides rendered under project/.
ROOT_DOCS = (
    "README.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "ROADMAP.md",
    "CODE_OF_CONDUCT.md",
)
# GitHub wiki chrome: not pages of the site.
SKIPPED_DOCS = {"_Sidebar.md", "_Footer.md"}
MEDIA_KIT = "assets/brand/doctoralia-scrapper-media-kit.zip"
EXTERNAL_RE = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//)", re.IGNORECASE)
ATTRIBUTE_RE = re.compile(r'\b(href|src)="([^"]*)"')
TAG_RE = re.compile(r"<[^>]+>")


class BuildError(Exception):
    """The site cannot be built from the current sources."""


@dataclass
class Sources:
    """Every source file of the site, mapped to its output path."""

    markdown: dict[Path, str] = field(default_factory=dict)
    assets: dict[Path, str] = field(default_factory=dict)


@dataclass
class Page:
    """One rendered Markdown page."""

    url: str
    source: Path
    title: str
    body: str
    headings: list[tuple[int, str, str]]
    text: str


def collect_sources(root: Path = ROOT) -> Sources:
    """Map docs/** and the root guides to their paths inside the site."""
    sources = Sources()
    docs = root / "docs"
    for file in sorted(docs.rglob("*")):
        if not file.is_file() or file.name in SKIPPED_DOCS:
            continue
        relative = file.relative_to(docs).as_posix()
        if file.suffix.lower() == ".md":
            sources.markdown[file] = f"docs/{relative[:-3]}.html"
        else:
            sources.assets[file] = f"docs/{relative}"
    for name in ROOT_DOCS:
        file = root / name
        if file.is_file():
            sources.markdown[file] = f"project/{name[:-3]}.html"
    return sources


def relative_url(page_url: str, target: str) -> str:
    """Return the relative link from ``page_url`` to ``target``."""
    start = os.path.dirname(page_url) or "."
    return quote(os.path.relpath(target, start).replace(os.sep, "/"))


def rewrite_url(
    href: str, source: Path, page_url: str, sources: Sources, root: Path = ROOT
) -> str:
    """Rewrite one href/src of a page rendered from ``source``.

    Repository files that are not part of the site point to GitHub.
    """
    if not href or href.startswith("#") or EXTERNAL_RE.match(href):
        return href
    raw_path, _, fragment = href.partition("#")
    suffix = f"#{fragment}" if fragment else ""
    decoded = unquote(raw_path)
    base = root if decoded.startswith("/") else source.parent
    resolved = Path(os.path.normpath(base / decoded.lstrip("/")))
    target = sources.markdown.get(resolved) or sources.assets.get(resolved)
    if target:
        return f"{relative_url(page_url, target)}{suffix}"
    if resolved == root or root in resolved.parents:
        if not resolved.exists():
            relative = source.relative_to(root).as_posix()
            raise BuildError(f"{relative}: link para arquivo inexistente: {href}")
        return f"{GITHUB_BLOB}/{quote(resolved.relative_to(root).as_posix())}{suffix}"
    return href


def slugify(text: str, used: dict[str, int]) -> str:
    """GitHub-style heading anchor, unique within the page."""
    normalized = unicodedata.normalize("NFKC", text).strip().lower()
    slug = re.sub(r"[^\w\- ]", "", normalized).replace(" ", "-") or "secao"
    count = used.get(slug, 0)
    used[slug] = count + 1
    return slug if count == 0 else f"{slug}-{count}"


def plain_text(markup: str) -> str:
    """Strip tags and collapse whitespace."""
    return re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", markup))).strip()


def highlight_code(code: str, language: str) -> str:
    """Pygments highlighting for fenced code blocks."""
    try:
        lexer = get_lexer_by_name(language or "text")
    except ClassNotFound:
        lexer = get_lexer_by_name("text")
    formatter = HtmlFormatter(nowrap=True)
    label = html.escape(language) if language else ""
    data = f' data-lang="{label}"' if label else ""
    return f'<pre class="code"{data}><code>{highlight(code, lexer, formatter)}</code></pre>'


def markdown_renderer() -> MarkdownIt:
    """CommonMark with tables and strikethrough; fences return full blocks."""
    renderer = MarkdownIt("commonmark", {"html": True})
    renderer.enable(["table", "strikethrough"])

    def fence(_self, tokens, index, _options, _env):  # type: ignore[no-untyped-def]
        token = tokens[index]
        language = token.info.strip().split()[0] if token.info.strip() else ""
        return highlight_code(token.content, language) + "\n"

    renderer.add_render_rule("fence", fence)
    return renderer


def render_markdown(
    source: Path, page_url: str, sources: Sources, root: Path = ROOT
) -> Page:
    """Render one Markdown file into a page."""
    renderer = markdown_renderer()
    tokens = renderer.parse(source.read_text(encoding="utf-8"))
    used: dict[str, int] = {}
    headings: list[tuple[int, str, str]] = []
    title = ""
    for index, token in enumerate(tokens):
        if token.type != "heading_open":
            continue
        inline = tokens[index + 1]
        text = plain_text(renderer.renderer.render([inline], renderer.options, {}))
        level = int(token.tag[1])
        anchor = slugify(text, used)
        token.attrSet("id", anchor)
        if level == 1 and not title:
            title = text
        elif level in (2, 3):
            headings.append((level, anchor, text))
    body = renderer.renderer.render(tokens, renderer.options, {})
    body = body.replace("<table>", '<div class="table-wrap"><table>').replace(
        "</table>", "</table></div>"
    )

    def replace(match: re.Match[str]) -> str:
        value = html.unescape(match.group(2))
        rewritten = rewrite_url(value, source, page_url, sources, root)
        return f'{match.group(1)}="{html.escape(rewritten, quote=True)}"'

    body = ATTRIBUTE_RE.sub(replace, body)
    if not title:
        title = source.stem.replace("-", " ").replace("_", " ").title()
    return Page(page_url, source, title, body, headings, plain_text(body))


def find_broken_links(pages: dict[str, str], files: set[str]) -> list[str]:
    """Internal links that point to nothing in the site."""
    broken = []
    for url, markup in sorted(pages.items()):
        for _attribute, value in ATTRIBUTE_RE.findall(markup):
            value = html.unescape(value)
            if not value or value.startswith("#") or EXTERNAL_RE.match(value):
                continue
            path = unquote(value.partition("#")[0].partition("?")[0])
            target = os.path.normpath(os.path.join(os.path.dirname(url), path))
            target = target.replace(os.sep, "/")
            if path.endswith("/") or target == ".":
                target = f"{target}/index.html".lstrip("./")
            if target not in files:
                broken.append(f"{url}: {value}")
    return broken


def short_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:10]


def navigation_html(navigation: list[dict], page_url: str) -> str:
    """The documentation sidebar."""
    parts = []
    for section in navigation:
        items = []
        for item in section["items"]:
            current = ' aria-current="page"' if item["url"] == page_url else ""
            href = relative_url(page_url, item["url"])
            items.append(
                f'<li><a href="{href}"{current}>{html.escape(item["title"])}</a></li>'
            )
        parts.append(
            f'<div class="nav-group"><p class="nav-title">'
            f'{html.escape(section["section"])}</p><ul>{"".join(items)}</ul></div>'
        )
    return "".join(parts)


def toc_html(headings: list[tuple[int, str, str]]) -> str:
    """The "on this page" list."""
    if len(headings) < 2:
        return ""
    items = "".join(
        f'<li class="toc-{level}"><a href="#{quote(anchor)}">{html.escape(text)}</a></li>'
        for level, anchor, text in headings
    )
    return (
        '<aside class="toc" aria-label="Nesta página"><p class="nav-title">'
        f"Nesta página</p><ul>{items}</ul></aside>"
    )


def fill(template: str, values: dict[str, str]) -> str:
    """Replace ``{{name}}`` placeholders; an unknown one is a build error."""

    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        if name not in values:
            raise BuildError(f"Placeholder desconhecido no template: {name}")
        return values[name]

    return re.sub(r"\{\{\s*([a-z_]+)\s*\}\}", replace, template)


def project_version(root: Path = ROOT) -> str:
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"$', text, re.MULTILINE)
    if not match:
        raise BuildError("Não encontrei a versão em pyproject.toml")
    return match.group(1)


def build_media_kit(brand: Path, target: Path) -> None:
    """Zip the brand files, with fixed timestamps so the archive is stable."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for file in sorted(brand.rglob("*")):
            if not file.is_file():
                continue
            name = f"doctoralia-scrapper-media-kit/{file.relative_to(brand).as_posix()}"
            info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, file.read_bytes())


def build(
    root: Path = ROOT, out: Path | None = None, site_url: str = DEFAULT_URL
) -> dict:
    """Build the whole site. Return a summary."""
    site_dir = root / "site"
    out = out or root / "_site"
    site_url = site_url.rstrip("/")
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(site_dir / "public", out)

    sources = collect_sources(root)
    for file, target in sources.assets.items():
        destination = out / target
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(file, destination)
    brand = root / "docs" / "assets" / "brand"
    for name in ("favicon.ico", "favicon.svg", "apple-touch-icon.png"):
        shutil.copyfile(brand / name, out / name)
    for file in sorted(brand.rglob("*")):
        if file.is_file():
            destination = out / "assets" / "brand" / file.relative_to(brand)
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(file, destination)
    build_media_kit(brand, out / MEDIA_KIT)

    version = project_version(root)
    navigation = json.loads((site_dir / "navigation.json").read_text(encoding="utf-8"))
    page_template = (site_dir / "page.html").read_text(encoding="utf-8")
    shell = (site_dir / "shell.html").read_text(encoding="utf-8")
    css_hash = short_hash((out / "assets" / "site.css").read_bytes())
    js_hash = short_hash((out / "assets" / "site.js").read_bytes())

    def wrap(url: str, title: str, description: str, content: str, kind: str) -> str:
        root_prefix = relative_url(url, "index.html")[: -len("index.html")] or "./"
        full_title = SITE_NAME if kind == "home" else f"{title} · {SITE_NAME}"
        return fill(
            shell,
            {
                "title": html.escape(full_title),
                "description": html.escape(description, quote=True),
                "canonical": f"{site_url}/{'' if url == 'index.html' else quote(url)}",
                "og_image": f"{site_url}/assets/brand/og-image.png",
                "root": root_prefix,
                "css_hash": css_hash,
                "js_hash": js_hash,
                "kind": kind,
                "content": content,
                "version": version,
                "repository": REPOSITORY_URL,
                "year": "2026",
            },
        )

    pages: dict[str, str] = {}
    search = []
    listed = {item["url"] for section in navigation for item in section["items"]}
    for source, url in sources.markdown.items():
        page = render_markdown(source, url, sources, root)
        edit = f"{REPOSITORY_URL}/edit/main/{source.relative_to(root).as_posix()}"
        content = fill(
            page_template,
            {
                "navigation": navigation_html(navigation, url),
                "toc": toc_html(page.headings),
                "body": page.body,
                "edit_url": edit,
            },
        )
        summary = page.text[:180].rsplit(" ", 1)[0]
        pages[url] = wrap(url, page.title, summary or DESCRIPTION, content, "doc")
        search.append(
            {
                "title": page.title,
                "url": url,
                "headings": [text for _level, _anchor, text in page.headings],
                "text": page.text[:6000],
            }
        )
    missing = sorted(listed - set(pages))
    if missing:
        raise BuildError(f"navigation.json aponta para páginas inexistentes: {missing}")

    landing = fill(
        (site_dir / "landing.html").read_text(encoding="utf-8"),
        {"version": version, "repository": REPOSITORY_URL, "media_kit": MEDIA_KIT},
    )
    pages["index.html"] = wrap("index.html", SITE_NAME, DESCRIPTION, landing, "home")
    not_found = (site_dir / "404.html").read_text(encoding="utf-8")
    # The 404 page is served for any path, so its links must be absolute.
    pages["404.html"] = (
        wrap("404.html", "Página não encontrada", DESCRIPTION, not_found, "error")
        .replace('href="./', 'href="/')
        .replace('src="./', 'src="/')
    )

    for url, markup in pages.items():
        destination = out / url
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(markup, encoding="utf-8")

    (out / "search-index.json").write_text(
        json.dumps(search, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    urls = "".join(
        f"<url><loc>{site_url}/{'' if url == 'index.html' else quote(url)}</loc></url>"
        for url in sorted(pages)
        if url != "404.html"
    )
    (out / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n',
        encoding="utf-8",
    )
    (out / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nSitemap: {site_url}/sitemap.xml\n", encoding="utf-8"
    )

    files = {
        path.relative_to(out).as_posix() for path in out.rglob("*") if path.is_file()
    }
    checked = {url: markup for url, markup in pages.items() if url != "404.html"}
    broken = find_broken_links(checked, files)
    if broken:
        raise BuildError("Links internos quebrados:\n  " + "\n  ".join(broken))
    return {
        "pages": len(pages),
        "files": len(files),
        "version": version,
        "out": str(out),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build the Doctoralia Scrapper site")
    parser.add_argument("--out", type=Path, default=None, help="Diretório de saída")
    parser.add_argument("--site-url", default=os.environ.get("SITE_URL") or DEFAULT_URL)
    args = parser.parse_args(argv)
    try:
        summary = build(ROOT, args.out, args.site_url)
    except BuildError as error:
        print(f"erro: {error}", file=sys.stderr)
        return 1
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
