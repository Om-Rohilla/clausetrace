import json

import pytest

from benchmark.scope.run import prior, sequence


def test_schedule_is_balanced():
    docs = [(i, "") for i in range(8)]
    claims = list(range(17))
    schedule = list(sequence(docs, claims))
    assert len(schedule) == len(set(schedule)) == 272
    assert sum(a == "graph" for _, _, a in schedule[::2]) == 68
    for left, right in zip(schedule[::2], schedule[1::2]):
        assert left[:2] == right[:2] and left[2] != right[2]


def test_resume_retains_failures_and_detects_gaps(tmp_path):
    docs, claims = [(12, "")], ["a", "b"]
    entry = (
        json.dumps({"doc": 12, "key": "a", "arm": "dense", "error": "provider"}) + "\n"
    )
    ledger = tmp_path / "predictions.jsonl"
    ledger.write_text(entry)
    assert prior(tmp_path, docs, claims) == {(12, "a", "dense")}
    ledger.write_text(entry + entry)
    with pytest.raises(ValueError, match="partial ledger"):
        prior(tmp_path, docs, claims)
