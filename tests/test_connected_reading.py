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
