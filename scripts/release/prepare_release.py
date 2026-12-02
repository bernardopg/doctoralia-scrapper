#!/usr/bin/env python3
"""Write the release commit content for the release train.

Bumps the version in ``pyproject.toml`` and ``src/version.py`` and turns the
``## [Unreleased]`` section of ``CHANGELOG.md`` into the new release, adding
the dependency updates found in the commits since the last tag.

The script only edits files. The release train (``auto-release.yml``) commits,
validates and publishes them. Run it by hand with ``--dry-run`` to preview the
next release::

    python scripts/release/prepare_release.py --last-tag v2.8.3 --dry-run
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPOSITORY_URL = "https://github.com/bernardopg/doctoralia-scrapper"
DEPENDABOT = "dependabot[bot]"
RECORD_SEPARATOR = "\x1e"
FIELD_SEPARATOR = "\x1f"

VERSION_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
# "Updates `pkg` from 1.0 to 1.1" (grouped) and
# "Bumps [pkg](url) from 1.0 to 1.1." (single update).
UPDATE_RE = re.compile(
    r"^(?:Updates `(?P<a>[^`]+)`|Bumps \[(?P<b>[^\]]+)\]\([^)]*\))"
    r" from (?P<old>\S+) to (?P<new>[^\s]+?)\.?$",
    re.MULTILINE,
)
PULL_REQUEST_RE = re.compile(r"\(#(\d+)\)\s*$")
ECOSYSTEMS = (
    ("github-actions", "GitHub Actions"),
    ("docker", "Imagens Docker"),
    ("python", "Pacotes Python"),
)


class ReleaseError(Exception):
    """The release cannot be prepared from the current repository state."""


@dataclass(frozen=True)
class Commit:
    """One commit since the last tag."""

    sha: str
    author: str
    subject: str
    body: str

    @property
    def is_dependabot(self) -> bool:
        return self.author == DEPENDABOT

    @property
    def pull_request(self) -> str | None:
        match = PULL_REQUEST_RE.search(self.subject)
        return match.group(1) if match else None


@dataclass
class DependencyUpdate:
    """The combined change of one dependency across the release."""

    name: str
    old: str
    new: str
    pull_requests: list[str] = field(default_factory=list)


def parse_commits(log: str) -> list[Commit]:
    """Parse ``git log --format=%H%x1f%an%x1f%s%x1f%b%x1e`` output."""
    commits = []
    for record in log.split(RECORD_SEPARATOR):
        record = record.strip("\n")
        if not record:
            continue
        sha, author, subject, body = (record.split(FIELD_SEPARATOR) + [""] * 4)[:4]
        commits.append(Commit(sha.strip(), author.strip(), subject.strip(), body))
    return commits


def read_commits(last_tag: str, root: Path = ROOT) -> list[Commit]:
    """Return the commits between ``last_tag`` and ``HEAD``, oldest first."""
    result = subprocess.run(  # nosec B603 B607 - fixed git command
        [
            "git",
            "log",
            "--reverse",
            "--format=%H%x1f%an%x1f%s%x1f%b%x1e",
            f"{last_tag}..HEAD",
        ],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return parse_commits(result.stdout)


Labels = dict[str, list[str]]


def ecosystem_of(commit: Commit, name: str, labels: Labels | None = None) -> str:
    """Classify a dependency update.

    The pull request labels set by ``.github/dependabot.yml`` decide when they
    are known; the commit text is the fallback.
    """
    pull_labels = (labels or {}).get(commit.pull_request or "", [])
    for label, ecosystem in (
        ("github-actions", "github-actions"),
        ("docker", "docker"),
        ("python", "python"),
    ):
        if label in pull_labels:
            return ecosystem
    text = f"{commit.subject}\n{commit.body}"
    if "github-actions" in commit.subject or "github_actions" in text:
        return "github-actions"
    if re.search(r"\bdocker\b", commit.subject):
        return "docker"
    # Actions are "owner/repo[/path]"; Python distributions never have a slash.
    if "/" in name:
        if re.search(r"compare/[0-9a-f]{40}\.\.\.[0-9a-f]{40}", commit.body):
            return "github-actions"
        return "docker"
    return "python"


def collect_updates(
    commits: list[Commit], labels: Labels | None = None
) -> dict[str, list[DependencyUpdate]]:
    """Group the Dependabot updates by ecosystem, one entry per dependency."""
    grouped: dict[str, dict[str, DependencyUpdate]] = {}
    for commit in commits:
        if not commit.is_dependabot:
            continue
        for match in UPDATE_RE.finditer(f"{commit.subject}\n{commit.body}"):
            name = match.group("a") or match.group("b")
            ecosystem = grouped.setdefault(ecosystem_of(commit, name, labels), {})
            update = ecosystem.get(name)
            if update is None:
                update = DependencyUpdate(name, match.group("old"), match.group("new"))
                ecosystem[name] = update
            else:
                # Oldest first: keep the first "from", take the latest "to".
                update.new = match.group("new")
            number = commit.pull_request
            if number and number not in update.pull_requests:
                update.pull_requests.append(number)
    return {
        key: sorted(values.values(), key=lambda item: item.name.lower())
        for key, values in grouped.items()
    }


def next_version(current: str, bump: str) -> str:
    """Return the next version. The train never makes a major release."""
    match = VERSION_RE.match(current)
    if not match:
        raise ReleaseError(f"Versão atual inválida: {current!r}")
    major, minor, patch = (int(part) for part in match.groups())
    if bump == "minor":
        return f"{major}.{minor + 1}.0"
    if bump == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ReleaseError(f"Bump inválido: {bump!r}")


def split_changelog(changelog: str) -> tuple[str, str, str]:
    """Split the changelog into (before, unreleased notes, after)."""
    match = re.search(r"^## \[Unreleased\][^\n]*\n", changelog, re.MULTILINE)
    if not match:
        raise ReleaseError("CHANGELOG.md não tem a seção '## [Unreleased]'")
    rest = changelog[match.end() :]
    following = re.search(r"^## \[", rest, re.MULTILINE)
    end = following.start() if following else len(rest)
    return changelog[: match.end()], rest[:end].strip("\n"), rest[end:]


def resolve_bump(requested: str, unreleased: str, commits: list[Commit]) -> str:
    """``auto`` is a minor for new features and a patch otherwise."""
    if requested != "auto":
        return requested
    if re.search(r"^### Added\b", unreleased, re.MULTILINE):
        return "minor"
    if any(re.match(r"feat(\([^)]*\))?:", commit.subject) for commit in commits):
        return "minor"
    return "patch"


def commit_notes(commits: list[Commit]) -> str:
    """Notes built from commit subjects, used when Unreleased is empty."""
    sections = {"feat": "### Added", "fix": "### Fixed"}
    notes: dict[str, list[str]] = {}
    for commit in commits:
        if commit.is_dependabot:
            continue
        match = re.match(r"(feat|fix)(?:\([^)]*\))?:\s*(.+)$", commit.subject)
        if not match:
            continue
        text = PULL_REQUEST_RE.sub("", match.group(2)).strip()
        text = text[:1].upper() + text[1:]
        number = commit.pull_request
        if number:
            text += f" ([#{number}]({REPOSITORY_URL}/pull/{number}))"
        notes.setdefault(sections[match.group(1)], []).append(f"- {text}")
    return "\n\n".join(
        f"{title}\n\n" + "\n".join(lines) for title, lines in notes.items()
    )


def dependency_notes(updates: dict[str, list[DependencyUpdate]]) -> str:
    """The "Dependencies" section of the release."""
    if not updates:
        return ""
    lines = ["### Dependencies", ""]
    for key, title in ECOSYSTEMS:
        items = updates.get(key)
        if not items:
            continue
        lines.append(f"- **{title}**")
        for item in items:
            links = ", ".join(
                f"[#{number}]({REPOSITORY_URL}/pull/{number})"
                for number in item.pull_requests
            )
            suffix = f" ({links})" if links else ""
            lines.append(f"  - `{item.name}` {item.old} → {item.new}{suffix}")
    return "\n".join(lines)


def build_changelog(
    changelog: str,
    version: str,
    previous: str,
    day: str,
    commits: list[Commit],
    labels: Labels | None = None,
) -> str:
    """Return the changelog with the new release section."""
    before, unreleased, after = split_changelog(changelog)
    if re.search(rf"^## \[{re.escape(version)}\]", changelog, re.MULTILINE):
        raise ReleaseError(f"CHANGELOG.md já tem a versão {version}")
    notes = unreleased or commit_notes(commits)
    dependencies = dependency_notes(collect_updates(commits, labels))
    if "### Dependencies" in notes:
        # The owner already described the updates by hand.
        dependencies = ""
    parts = [part for part in (notes, dependencies) if part]
    if dependencies and not notes:
        parts.insert(
            0,
            "Atualização de dependências, sem mudança de comportamento. "
            "Publicada automaticamente depois da verificação completa.",
        )
    if not parts:
        parts = ["Sem mudança de comportamento. Atualização opcional."]
    section = f"## [{version}] - {day}\n\n" + "\n\n".join(parts) + "\n\n"
    result = f"{before}\n{section}{after}"

    link = f"- [{version}]: {REPOSITORY_URL}/compare/v{previous}...v{version}\n"
    previous_link = re.search(rf"^- \[{re.escape(previous)}\]: .*\n", result, re.M)
    if previous_link:
        result = (
            result[: previous_link.start()] + link + result[previous_link.start() :]
        )
    return result


def replace_once(text: str, pattern: str, replacement: str, name: str) -> str:
    """Replace exactly one match or fail: a silent no-op would ship a lie."""
    updated, count = re.subn(pattern, replacement, text, count=1, flags=re.MULTILINE)
    if count != 1:
        raise ReleaseError(f"Não encontrei a versão em {name}")
    return updated


def current_version(root: Path = ROOT) -> str:
    """Read the project version from ``pyproject.toml``."""
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version = "([^"]+)"$', text, re.MULTILINE)
    if not match:
        raise ReleaseError("Não encontrei a versão em pyproject.toml")
    return match.group(1)


def prepare(
    root: Path,
    commits: list[Commit],
    bump: str = "auto",
    day: str | None = None,
    dry_run: bool = False,
    labels: Labels | None = None,
) -> dict[str, object]:
    """Edit the version files and the changelog. Return a summary."""
    pyproject = root / "pyproject.toml"
    version_file = root / "src" / "version.py"
    changelog_file = root / "CHANGELOG.md"

    previous = current_version(root)
    source = version_file.read_text(encoding="utf-8")
    if f'VERSION = "{previous}"' not in source:
        raise ReleaseError(
            "src/version.py e pyproject.toml declaram versões diferentes"
        )

    changelog = changelog_file.read_text(encoding="utf-8")
    _, unreleased, _ = split_changelog(changelog)
    resolved = resolve_bump(bump, unreleased, commits)
    version = next_version(previous, resolved)
    new_changelog = build_changelog(
        changelog, version, previous, day or date.today().isoformat(), commits, labels
    )

    if not dry_run:
        pyproject.write_text(
            replace_once(
                pyproject.read_text(encoding="utf-8"),
                rf'^version = "{re.escape(previous)}"$',
                f'version = "{version}"',
                "pyproject.toml",
            ),
            encoding="utf-8",
        )
        version_file.write_text(
            replace_once(
                source,
                rf'^VERSION = "{re.escape(previous)}"$',
                f'VERSION = "{version}"',
                "src/version.py",
            ),
            encoding="utf-8",
        )
        changelog_file.write_text(new_changelog, encoding="utf-8")

    updates = collect_updates(commits, labels)
    return {
        "version": version,
        "previous": previous,
        "bump": resolved,
        "commits": len(commits),
        "dependency_updates": sum(len(items) for items in updates.values()),
    }


def load_labels(path: Path) -> Labels:
    """Read ``gh pr list --json number,labels`` output."""
    pulls = json.loads(path.read_text(encoding="utf-8"))
    return {
        str(pull["number"]): [label["name"] for label in pull.get("labels", [])]
        for pull in pulls
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--last-tag", required=True, help="Tag da última release")
    parser.add_argument("--bump", choices=("auto", "patch", "minor"), default="auto")
    parser.add_argument("--date", help="Data da release (AAAA-MM-DD); padrão: hoje")
    parser.add_argument(
        "--pull-labels",
        type=Path,
        help="JSON de `gh pr list --json number,labels` para classificar os updates",
    )
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    parser.add_argument(
        "--dry-run", action="store_true", help="Só calcula; não grava arquivos"
    )
    args = parser.parse_args(argv)

    try:
        labels = load_labels(args.pull_labels) if args.pull_labels else None
        commits = read_commits(args.last_tag, args.root)
        summary = prepare(
            args.root, commits, args.bump, args.date, args.dry_run, labels
        )
    except (ReleaseError, subprocess.CalledProcessError, ValueError) as error:
        print(f"erro: {error}", file=sys.stderr)
        return 1
    print(json.dumps(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
