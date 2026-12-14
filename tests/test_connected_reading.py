import json
from pathlib import Path

import pytest

from experiments.reading import inputs, manifest, payload, plan
from experiments.reading_score import audit


def test_development_only_and_reading_content():
    with pytest.raises(ValueError):
        list(inputs("test"))
    items = list(plan("pilot"))
    assert len(items) == 102
    assert sum(not r["shared"] for r, *_ in items) == 65
    for row, body, _, q, passages in items:
        assert body == payload(q, passages)
        assert body["model"] == "qwen3.5:9b"
        content = body["messages"][1]["content"]
        assert q in content and row["key"] not in content
        assert all(f"[{i}] {u.text}" in content for i, u in passages.items())
        assert row["context"] <= 640 and len(passages) <= 12
        assert "EXCEPTION_TO" not in content and "ITEM_OF" not in content


def test_incomplete_reading_rejected(tmp_path: Path):
    (tmp_path / "manifest.json").write_text(json.dumps(manifest("pilot")))
    with pytest.raises(ValueError, match="Missing decisions"):
        audit(tmp_path, "pilot")


def test_structural_replay_blocks_missing_requests(tmp_path):
    from experiments import traversal, traversal_score

    (tmp_path / "manifest.json").write_text(json.dumps(traversal.manifest()))
    (tmp_path / "links.jsonl").write_text("")
    with pytest.raises(ValueError):
        traversal_score.materialize(tmp_path)


def test_reject_unverifiable_pilot_changes(tmp_path):
    from benchmark.run import lines
    from experiments.reading_score import audit

    root = Path("experiments/records/connected-pilot")
    rows = lines(root / "calls.jsonl")
    duplicate = next(row for row in rows if row["shared"])
    duplicate["raw"] = (
        '{"cite":[],"label":"NotMentioned"}'
        if "Entailment" in duplicate["raw"]
        else '{"cite":["c0"],"label":"Entailment"}'
    )
    (tmp_path / "calls.jsonl").write_text("\n".join(json.dumps(row) for row in rows))
    (tmp_path / "manifest.json").write_bytes((root / "manifest.json").read_bytes())
    with pytest.raises(ValueError, match="duplicate"):
        audit(tmp_path, "pilot")
