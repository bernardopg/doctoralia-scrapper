"""Edge branches of the JSON workspace: unreadable files, filters, failures."""

import json
import os
from pathlib import Path
from unittest.mock import patch

import pytest

from src.db.review_store import PendingDraftConflict
from src.services.workspace_service import WorkspaceService

URL = "https://www.doctoralia.com.br/medico/exemplo"


def _write(path: Path, payload, mtime=None):
    path.write_text(
        payload if isinstance(payload, str) else json.dumps(payload),
        encoding="utf-8",
    )
    if mtime is not None:
        os.utime(path, (mtime, mtime))


def _snapshot(day, status="complete", reviews=None):
    return {
        "doctor_name": "Dra Exemplo",
        "url": URL,
        "extraction_timestamp": f"2026-01-0{day}T10:00:00",
        "collection": {"status": status},
        "reviews": (
            reviews
            if reviews is not None
            else [{"id": "doctoralia:1", "comment": "Ótima", "rating": 5}]
        ),
    }


@pytest.fixture
def service(tmp_path):
    _write(tmp_path / "a.json", _snapshot(1), mtime=1_000)
    _write(tmp_path / "b.json", _snapshot(2), mtime=2_000)
    return WorkspaceService(tmp_path)


def test_unreadable_entries_are_skipped(tmp_path):
    assert WorkspaceService(tmp_path / "missing")._load_json_snapshots() == []

    _write(tmp_path / "broken.json", "{")
    _write(tmp_path / "odd.json", {"reviews": [], "doctor": "not a dict"})
    _write(tmp_path / "good.json", _snapshot(1))
    _write(tmp_path / "gone.json", _snapshot(1))
    real_stat = Path.stat

    def stat(path, *args, **kwargs):
        if path.name == "gone.json":
            raise OSError("vanished")
        return real_stat(path, *args, **kwargs)

    with patch.object(Path, "stat", stat):
        snapshots = WorkspaceService(tmp_path)._load_json_snapshots()
    assert [item["filename"] for item in snapshots] == ["good.json"]


def test_filters_and_searches_without_matches(service):
    assert service.get_history(date_to="2000-01-01")["entries"] == []
    assert service.get_history(search="nada-disso")["entries"] == []
    assert service.get_profile_detail("unknown") is None
    with patch.object(service, "list_profiles", return_value=[{"id": "ghost"}]):
        assert service.get_profile_detail("ghost") is None
    assert service.list_pending_responses(favorites_only=True)["items"] == []
    assert service.list_pending_responses(search="nada-disso")["items"] == []
    assert WorkspaceService._format_file_size(2048) == "2.0 KB"
    assert WorkspaceService._format_file_size(3 * 1024 * 1024) == "3.0 MB"


def test_reports_skip_profiles_without_outdated_complete_snapshots(tmp_path):
    _write(tmp_path / "single.json", {**_snapshot(1), "url": URL + "-unico"})
    _write(tmp_path / "complete.json", _snapshot(2), mtime=2_000)
    _write(tmp_path / "partial.json", _snapshot(1, status="partial"), mtime=1_000)
    reports = WorkspaceService(tmp_path).get_reports()
    assert reports["cleanup_candidates"] == []


def test_save_generated_response_edges(service, tmp_path):
    profile_id = service.list_profiles()[0]["profile_id"]
    saved = service.save_generated_response(
        profile_id, "doctoralia:1", "Obrigada!", snapshot="db:run-1"
    )
    assert saved["file"] == "b.json"
    assert service.save_generated_response("unknown", "doctoralia:1", "x") is None

    with patch(
        "src.services.workspace_service.write_json_atomic",
        side_effect=OSError("disk full"),
    ):
        assert service.save_generated_response(profile_id, "doctoralia:1", "x") is None

    database = WorkspaceService(tmp_path, payload_source=lambda: [])
    with patch(
        "src.services.storage_backend.ensure_draft_editable",
        side_effect=PendingDraftConflict("pending"),
    ):
        with pytest.raises(PendingDraftConflict):
            database.save_generated_response(profile_id, "doctoralia:1", "y")


def test_delete_and_prune_tolerate_vanished_files(service, tmp_path):
    assert service.delete_snapshot("unknown.json") is None

    history = service.get_history()
    with patch.object(
        WorkspaceService,
        "get_history",
        return_value={**history, "entries": [{"filename": "ghost.json"}]},
    ):
        assert service.delete_snapshot("ghost.json") is None

    with patch.object(WorkspaceService, "delete_snapshot", return_value=None):
        result = service.prune_outdated_snapshots()
    assert result["files"] == []
