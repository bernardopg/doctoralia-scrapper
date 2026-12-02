"""Tests for the release train's release preparation script."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1] / "scripts" / "release" / "prepare_release.py"
)
spec = importlib.util.spec_from_file_location("prepare_release", SCRIPT)
assert spec and spec.loader
release = importlib.util.module_from_spec(spec)
sys.modules["prepare_release"] = release
spec.loader.exec_module(release)

GROUP_BODY = """Bumps the python group with 2 updates:

Updates `fastapi` from 0.130.0 to 0.131.2
- [Release notes](https://github.com/fastapi/fastapi/releases)

Updates `redis` from 6.1.0 to 6.2.0
- [Release notes](https://github.com/redis/redis-py/releases)

---
updated-dependencies:
- dependency-name: fastapi
  update-type: version-update:semver-minor
...
"""
ACTIONS_BODY = """Updates `actions/checkout` from 7.0.1 to 7.0.2
- [Commits](https://github.com/actions/checkout/compare/3d3c42e5aac5ba805825da76410c181273ba90b1...4ef51f69ca6347aaa76a5e64a87eac9c0c909f71)
"""

CHANGELOG = """# Changelog

Intro.

## [Unreleased]

## [2.8.3] - 2026-11-16

Notas antigas.

- [2.8.3]: https://github.com/bernardopg/doctoralia-scrapper/compare/v2.8.2...v2.8.3
"""


def commit(subject: str, body: str = "", author: str = "dependabot[bot]"):
    return release.Commit("a" * 40, author, subject, body)


@pytest.fixture
def project(tmp_path: Path) -> Path:
    (tmp_path / "src").mkdir()
    (tmp_path / "pyproject.toml").write_text(
        '[project]\nname = "doctoralia-scrapper"\nversion = "2.8.3"\n\n'
        '[tool.other]\nversion = "1.0"\n',
        encoding="utf-8",
    )
    (tmp_path / "src" / "version.py").write_text(
        '"""Version."""\n\nVERSION = "2.8.3"\n', encoding="utf-8"
    )
    (tmp_path / "CHANGELOG.md").write_text(CHANGELOG, encoding="utf-8")
    return tmp_path


def test_parse_commits_reads_git_log_records():
    log = "abc\x1fdependabot[bot]\x1fchore(deps): bump x (#1)\x1fbody\nline\x1e\n"
    log += "def\x1fBernardo\x1ffix: y\x1f\x1e\n"

    commits = release.parse_commits(log)

    assert [item.sha for item in commits] == ["abc", "def"]
    assert commits[0].is_dependabot and commits[0].pull_request == "1"
    assert commits[0].body == "body\nline"
    assert not commits[1].is_dependabot and commits[1].pull_request is None


def test_collect_updates_merges_repeated_dependencies_and_ecosystems():
    commits = [
        commit("chore(deps): bump the python group with 2 updates (#10)", GROUP_BODY),
        commit(
            "chore(deps): bump fastapi from 0.131.2 to 0.131.3 (#12)",
            "Bumps [fastapi](https://github.com/fastapi/fastapi) "
            "from 0.131.2 to 0.131.3.",
        ),
        commit(
            "chore(deps): bump the github-actions group with 1 update (#11)",
            ACTIONS_BODY,
        ),
        commit("fix: unrelated `x` from 1 to 2", author="Bernardo"),
    ]

    updates = release.collect_updates(commits)

    python = {item.name: item for item in updates["python"]}
    assert (python["fastapi"].old, python["fastapi"].new) == ("0.130.0", "0.131.3")
    assert python["fastapi"].pull_requests == ["10", "12"]
    assert python["redis"].new == "6.2.0"
    assert [item.name for item in updates["github-actions"]] == ["actions/checkout"]


def test_pull_request_labels_decide_the_ecosystem():
    commits = [
        commit(
            "chore(deps): bump redis from 8.2-alpine to 8.4-alpine (#20)",
            "Bumps redis from 8.2-alpine to 8.4-alpine.",
        ),
        commit(
            "chore(deps): bump redis from 6.1.0 to 6.2.0 (#21)",
            "Bumps [redis](https://github.com/redis/redis-py) from 6.1.0 to 6.2.0.",
        ),
    ]

    updates = release.collect_updates(commits, {"20": ["dependencies", "docker"]})

    assert [item.new for item in updates["python"]] == ["6.2.0"]


@pytest.mark.parametrize(("bump", "expected"), [("patch", "2.8.4"), ("minor", "2.9.0")])
def test_next_version(bump: str, expected: str):
    assert release.next_version("2.8.3", bump) == expected


def test_next_version_rejects_prereleases_and_major():
    with pytest.raises(release.ReleaseError):
        release.next_version("2.8.3-rc.1", "patch")
    with pytest.raises(release.ReleaseError):
        release.next_version("2.8.3", "major")


def test_auto_bump_is_minor_only_for_features():
    assert release.resolve_bump("auto", "", [commit("chore(deps): bump x")]) == "patch"
    assert release.resolve_bump("auto", "### Added\n\n- x", []) == "minor"
    feature = [commit("feat(api): new endpoint (#3)", author="Bernardo")]
    assert release.resolve_bump("auto", "", feature) == "minor"
    assert release.resolve_bump("patch", "### Added", feature) == "patch"


def test_prepare_writes_versions_and_changelog(project: Path):
    commits = [
        commit("chore(deps): bump the python group with 2 updates (#10)", GROUP_BODY)
    ]

    summary = release.prepare(project, commits, day="2026-12-07")

    assert summary == {
        "version": "2.8.4",
        "previous": "2.8.3",
        "bump": "patch",
        "commits": 1,
        "dependency_updates": 2,
    }
    pyproject = (project / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "2.8.4"' in pyproject and 'version = "1.0"' in pyproject
    assert 'VERSION = "2.8.4"' in (project / "src" / "version.py").read_text(
        encoding="utf-8"
    )
    changelog = (project / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [Unreleased]\n\n## [2.8.4] - 2026-12-07\n\n" in changelog
    assert "### Dependencies" in changelog
    assert (
        "  - `fastapi` 0.130.0 → 0.131.2 "
        "([#10](https://github.com/bernardopg/doctoralia-scrapper/pull/10))"
    ) in changelog
    assert changelog.index("## [2.8.4]") < changelog.index("## [2.8.3]")
    assert changelog.index("- [2.8.4]: ") < changelog.index("- [2.8.3]: ")
    assert "compare/v2.8.3...v2.8.4" in changelog


def test_prepare_moves_unreleased_notes_into_the_release(project: Path):
    changelog = project / "CHANGELOG.md"
    changelog.write_text(
        CHANGELOG.replace(
            "## [Unreleased]\n", "## [Unreleased]\n\n### Added\n\n- Novo recurso.\n"
        ),
        encoding="utf-8",
    )

    summary = release.prepare(project, [], day="2026-12-07")

    text = changelog.read_text(encoding="utf-8")
    assert summary["version"] == "2.9.0"
    assert (
        "## [Unreleased]\n\n## [2.9.0] - 2026-12-07\n\n### Added\n\n- Novo recurso."
        in text
    )
    assert "### Dependencies" not in text


def test_prepare_uses_commit_subjects_when_unreleased_is_empty(project: Path):
    commits = [
        commit("fix(api): reject empty url (#7)", author="Bernardo"),
        commit("docs: typo", author="Bernardo"),
    ]

    release.prepare(project, commits, day="2026-12-07")

    text = (project / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "### Fixed\n\n- Reject empty url ([#7](" in text
    assert "typo" not in text


def test_dry_run_changes_nothing(project: Path):
    before = {
        path: path.read_text(encoding="utf-8")
        for path in project.rglob("*")
        if path.is_file()
    }

    summary = release.prepare(project, [], dry_run=True)

    assert summary["version"] == "2.8.4"
    assert before == {
        path: path.read_text(encoding="utf-8")
        for path in project.rglob("*")
        if path.is_file()
    }


def test_prepare_fails_when_version_sources_disagree(project: Path):
    (project / "src" / "version.py").write_text('VERSION = "2.8.2"\n', encoding="utf-8")

    with pytest.raises(release.ReleaseError, match="versões diferentes"):
        release.prepare(project, [])


def test_prepare_fails_without_unreleased_section(project: Path):
    (project / "CHANGELOG.md").write_text("# Changelog\n", encoding="utf-8")

    with pytest.raises(release.ReleaseError, match="Unreleased"):
        release.prepare(project, [])


def test_main_reports_errors_without_traceback(project: Path, capsys, monkeypatch):
    monkeypatch.setattr(release, "read_commits", lambda *_: [])
    (project / "CHANGELOG.md").write_text("# Changelog\n", encoding="utf-8")

    code = release.main(["--last-tag", "v2.8.3", "--root", str(project)])

    assert code == 1
    assert "erro:" in capsys.readouterr().err


def test_main_prints_json_summary(project: Path, capsys, monkeypatch):
    monkeypatch.setattr(release, "read_commits", lambda *_: [])
    labels = project / "labels.json"
    labels.write_text(
        json.dumps([{"number": 1, "labels": [{"name": "docker"}]}]), encoding="utf-8"
    )

    code = release.main(
        [
            "--last-tag",
            "v2.8.3",
            "--root",
            str(project),
            "--date",
            "2026-12-07",
            "--pull-labels",
            str(labels),
        ]
    )

    assert code == 0
    assert json.loads(capsys.readouterr().out)["version"] == "2.8.4"
