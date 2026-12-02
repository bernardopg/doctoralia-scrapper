"""Unit checks for the legacy draft repair in migration 0005 (SQLite)."""

import importlib
import json
import uuid
from datetime import datetime, timezone

import sqlalchemy as sa

migration = importlib.import_module(
    "src.db.migrations.versions.0005_repair_draft_provenance"
)


def test_helpers_treat_unparseable_snapshots_as_uncertain():
    assert migration._uncertain_time(b"not json") is True
    assert migration._matches_original(b'{"reviews": {}}', "s1", {}) is False
    assert migration._matches_original(b"not json", "s1", {}) is False


def _create_tables(engine):
    metadata = sa.MetaData()
    for name, table in migration._tables().items():
        sa.Table(name, metadata, *(sa.Column(c.name, c.type) for c in table.columns))
    metadata.create_all(engine)


def test_repair_marks_non_text_drafts_and_skips_existing_marker():
    engine = sa.create_engine("sqlite://")
    _create_tables(engine)
    tables = migration._tables()
    observed = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
    payload = {"id": "s1", "generated_response": 5}
    original = json.dumps(
        {"extraction_timestamp": observed.isoformat(), "reviews": [payload]}
    ).encode()
    repair_id = str(uuid.uuid5(uuid.NAMESPACE_URL, "doctoralia:legacy-draft:r1"))
    with engine.begin() as conn:
        conn.execute(sa.insert(tables["profiles"]).values(id="p1", workspace_id="w"))
        conn.execute(
            sa.insert(tables["reviews"]).values(
                id="r1", profile_id="p1", source_id="s1"
            )
        )
        conn.execute(
            sa.insert(tables["scrape_runs"]).values(id="run1", started_at=observed)
        )
        conn.execute(
            sa.insert(tables["review_observations"]).values(
                review_id="r1", run_id="run1", payload=payload
            )
        )
        conn.execute(
            sa.insert(tables["snapshot_imports"]).values(
                id="snap1", original_bytes=original
            )
        )
        conn.execute(
            sa.insert(tables["snapshot_reconciliations"]).values(
                snapshot_id="snap1", run_id="run1", report={}
            )
        )
        # A marker left by an earlier attempt under another snapshot.
        conn.execute(
            sa.insert(tables["snapshot_rejections"]).values(
                id=repair_id, snapshot_id="older", kind="draft", payload={}
            )
        )

        migration._repair_workspace(conn, tables, "w")

        state = conn.execute(sa.select(tables["snapshot_draft_state"])).one()
        rejections = conn.execute(sa.select(tables["snapshot_rejections"])).all()
    engine.dispose()
    assert state.body is None
    assert [row.id for row in rejections] == [repair_id]
