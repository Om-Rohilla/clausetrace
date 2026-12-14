from types import SimpleNamespace

import pytest

from benchmark.challenge import STAGES
from challenger import MODELS, payload
from graph import units


def test_two_disjoint_development_groups():
    indices = list(range(61))
    assert indices[STAGES["pilot"]] == [0, 1, 2]
    assert indices[STAGES["confirmation"]] == list(range(3, 11))


@pytest.mark.parametrize("reader", MODELS)
def test_reader_only_sees_excerpt_text_and_neutral_ids(reader):
    claim = "The vendor must insure sketches."
    excerpt = SimpleNamespace(text="Drawings require insurance.", gold="hidden")
    body = payload(reader, claim, {"c19": excerpt})
    assert "hidden" not in str(body)
    if reader == "gemma":
        assert body["format"]["properties"]["cite"]["items"]["enum"] == ["c19"]
    prompt = body["messages"][1]["content"]
    assert claim in prompt and "[c19] Drawings require insurance." in prompt
    assert "EXCEPTION_TO" not in prompt


def test_identical_excerpts_and_token_caps_with_mlx_schema_instructions():
    text = "Files must be returned to the vendor."
    inputs = {u.id: u for u in units(text)}
    a, b = [payload(name, "The vendor can keep files.", inputs) for name in MODELS]
    assert a["messages"][1] == b["messages"][1] and a["options"] == b["options"]
    assert b["messages"][0]["content"].startswith(a["messages"][0]["content"])
    assert "format" not in b and '"cite"' in b["messages"][0]["content"]
    assert b["think"] is False


def test_audit_rejects_duplicate_pairs(tmp_path):
    import json
    from pathlib import Path
    from shutil import copyfile

    from benchmark.reader_audit import audit

    src = Path("benchmark/results/dev")
    for name in ("manifest.json", "predictions.jsonl"):
        copyfile(src / name, tmp_path / name)
    ledger = tmp_path / "predictions.jsonl"
    rows = ledger.read_text().splitlines()
    row = json.loads(rows[0])
    row["run"] = "another-attempt"
    rows[1] = json.dumps(row)
    ledger.write_text("\n".join(rows) + "\n")
    with pytest.raises(ValueError, match="Duplicate claim"):
        audit(tmp_path)


def test_coverage_rejects_repeated_rows(tmp_path, monkeypatch):
    from benchmark import coverage

    monkeypatch.setattr(coverage, "group", lambda: ([(1, "Sample.")], ["a"]))
    monkeypatch.setattr(coverage.Path, "read_text", lambda *_: '{"documents":[]}')
    row = {"doc": 1, "claim": "a", "k": 3, "arm": "graph"}
    monkeypatch.setattr(coverage, "lines", lambda *_: [row] * 4)
    with pytest.raises(ValueError, match="duplicate retrieval"):
        coverage.score(tmp_path)


def test_development_table_matches_confirmation_only():
    from pathlib import Path

    from benchmark.study_release import PUBLIC, aggregate, read
    from review_reader import QWEN_DIGEST

    data = aggregate()
    assert data == read(PUBLIC)
    assert data["split"] == "dev" and data["agreements"] == 8
    assert [m["model"] for m in data["readers"]] == ["qwen2.5:3b", "qwen3.5:9b"]
    assert (
        read(Path("benchmark/readers/qwen-confirmation/manifest.json"))["digest"]
        == QWEN_DIGEST
    )
