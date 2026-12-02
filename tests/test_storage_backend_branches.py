"""Draft mirroring and JSON export branches that need no database."""

import json

import pytest

from src.db.review_store import PendingDraftConflict, StorageError
from src.services import storage_backend
from tests.test_postgres_backend import URL, review, write_snapshot


class FailingRunner:
    def __init__(self, exc):
        self.exc = exc

    def run(self, _work):
        raise self.exc


@pytest.fixture
def runtime(monkeypatch):
    def use(exc):
        monkeypatch.setattr(
            storage_backend, "_runtime", lambda: (FailingRunner(exc), "ws")
        )

    return use


def test_ensure_draft_editable_branches(runtime):
    runtime(StorageError("review has no stable identity"))
    storage_backend.ensure_draft_editable(URL, "doctoralia:1")

    runtime(PendingDraftConflict("pending"))
    with pytest.raises(PendingDraftConflict):
        storage_backend.ensure_draft_editable(URL, "doctoralia:1")


def test_record_draft_branches(runtime):
    runtime(PendingDraftConflict("pending"))
    with pytest.raises(PendingDraftConflict):
        storage_backend.record_draft(URL, "doctoralia:1", "Texto", 1)

    runtime(StorageError("not stored"))
    storage_backend.record_draft(URL, "doctoralia:1", "Texto", 1)

    runtime(ConnectionError("database down"))
    storage_backend.record_draft(URL, "doctoralia:1", "Texto", 1)


def test_export_skips_unknown_and_unchanged_drafts(tmp_path):
    write_snapshot(
        tmp_path,
        "a.json",
        1,
        [review(1, "Igual"), review(2, "Outro"), review(3)],
    )
    drafts = {(URL, "doctoralia:1"): "Igual", (URL, "doctoralia:3"): "Novo"}

    report = storage_backend.export_drafts_to_json(tmp_path, drafts)

    assert report == {"updated": 1, "unchanged": 1, "files": 1}
    saved = json.loads((tmp_path / "a.json").read_text())["reviews"]
    assert saved[1]["generated_response"] == "Outro"
    assert saved[2]["generated_response"] == "Novo"
