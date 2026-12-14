import pytest

from scripts.verify_release import recount, verified


def test_release_refuses_changed_files(tmp_path):
    file = tmp_path / "ledger"
    file.write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA-256"):
        verified(file, "0" * 64)


def test_release_recounts_errors_and_detects_stale_scores():
    gold = {(1, "a"): "Entailment"}
    dense = {
        "doc": 1,
        "key": "a",
        "arm": "dense",
        "label": "Entailment",
        "error": None,
        "ms": 10,
    }
    graph = dict(dense, arm="graph", label=None, error="ambiguous party")
    summary = {
        "dense": {"n": 1, "accuracy": 1, "mean_ms": 10, "errors": {}},
        "graph": {
            "n": 1,
            "accuracy": 0,
            "mean_ms": 10,
            "errors": {"ambiguous party": 1},
        },
        "paired": {"wins": 0, "losses": 1, "ties": 0, "delta_pp": -100},
    }
    recount(gold, [graph, dense], summary)
    with pytest.raises(ValueError, match="Duplicate"):
        recount(gold, [dense, dense], summary)
    summary["graph"]["accuracy"] = 1
    with pytest.raises(ValueError, match="graph accuracy"):
        recount(gold, [graph, dense], summary)
