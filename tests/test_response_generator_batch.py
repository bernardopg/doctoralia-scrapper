"""Batch generation from the latest extraction folder (used by the daemon)."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from src.response_generator import ResponseGenerator


@pytest.fixture
def generator(tmp_path):
    config = SimpleNamespace(
        data_dir=tmp_path,
        user_profile=SimpleNamespace(display_name="Dra. Exemplo"),
        generation=SimpleNamespace(mode="local"),
    )
    return ResponseGenerator(config, logger=MagicMock())


def _extraction(tmp_path, name, payload):
    folder = tmp_path / "extractions" / name
    folder.mkdir(parents=True)
    if payload is not None:
        (folder / "without_replies.json").write_text(
            json.dumps(payload), encoding="utf-8"
        )
    return folder


REVIEWS = [
    {"id": "r1", "author": "Ana Souza", "comment": "Ótima médica", "rating": 5},
    {"id": "r2", "author": "Bruno Lima", "comment": "Atenciosa", "rating": 4},
]


def test_nothing_to_do_without_extractions(generator, tmp_path):
    assert generator.generate_for_latest() == ([], None)
    (tmp_path / "extractions").mkdir()
    assert generator.find_latest_extraction() is None


@pytest.mark.parametrize(
    "payload", [None, {"reviews": []}, {"reviews": [{"id": "done"}]}]
)
def test_no_new_reviews(generator, tmp_path, payload):
    generator.save_processed_reviews({"done"})
    _extraction(tmp_path, "20260101", payload)
    assert generator.generate_for_latest() == ([], None)


def test_generates_files_and_skips_failures(generator, tmp_path):
    _extraction(tmp_path, "20260101", {"reviews": [{"id": "old"}]})
    _extraction(tmp_path, "20260102", {"reviews": REVIEWS})
    real = generator.generate_response

    def flaky(review, *args, **kwargs):
        if review["id"] == "r2":
            raise ValueError("provider refused")
        return real(review, *args, **kwargs)

    with patch.object(generator, "generate_response", side_effect=flaky):
        responses, consolidated = generator.generate_for_latest()

    assert [item["review_id"] for item in responses] == ["r1"]
    text = Path(consolidated).read_text(encoding="utf-8")
    assert "Ana Souza" in text and "Dra. Exemplo" in text
    assert generator.load_processed_reviews() == {"r1"}


def test_helpers_cover_alternate_shapes(generator):
    generator.processed_file.write_text("{broken", encoding="utf-8")
    assert generator.load_processed_reviews() == set()
    assert generator._get_review_author({"author_info": {"name": "Ana"}}) == "Ana"
    prompt = generator._build_user_prompt(
        {"comment": "Boa"},
        {"name": "Dra. X", "specialty": "Pediatria", "profile_url": "https://x"},
        "pt-BR",
    )
    assert "Pediatria" in prompt and "https://x" in prompt
