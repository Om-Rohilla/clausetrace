from copy import deepcopy

import pytest

from benchmark.corpus import strip
from benchmark.specialist.inputs import windows
from benchmark.specialist.score import ledger, paired, predict


def test_windows_preserve_source_order_and_every_token():
    sizes = {"c10": 120, "c2": 509, "c4": 4}
    for style in ("single", "packed"):
        groups = list(windows(list(sizes), sizes, 23, style))
        assert all(26 + sum(n for _, _, n in w) <= 512 for w in groups)
        assert [
            (i, j) for w in groups for i, start, n in w for j in range(start, start + n)
        ] == [(i, j) for i in ("c2", "c4", "c10") for j in range(sizes[i])]
        if style == "single":
            assert all(len(w) == 1 for w in groups)


def test_no_annotation_or_identifier_shortcut():
    raw = {
        "documents": [
            {
                "id": 30,
                "text": "Restricted copies.",
                "annotation_sets": [
                    {"annotations": {"q": {"choice": "Contradiction", "spans": [4]}}}
                ],
            }
        ],
        "labels": {"q": {"hypothesis": "All copies are allowed."}},
    }
    other = deepcopy(raw)
    other["documents"][0]["annotation_sets"] = [
        {"annotations": {"q": {"choice": "Entailment", "spans": []}}}
    ]
    assert strip(raw) == strip(other)
    p = {"w1": [0.1, 0.5, 0.4], "w2": [0.3, 0.1, 0.6]}
    assert predict(p, ["w1", "w2"], 0.5) == 2
    assert predict(p, ["w1", "w2"], 0.4) == 1
    assert predict(p, [], 0.5) == 3


def test_disagreements_are_paired_per_agreement():
    dense = {(i, j): (0, 0) for i in range(2) for j in range(17)}
    graph = {(i, j): (1, i) for i, j in dense}
    r = paired(dense, graph)
    assert (r["wins"], r["ties"], r["changed_labels"]) == (17, 17, 34)
    assert r["interval_pp"] == [0, 100]
    graph.pop((0, 0))
    with pytest.raises(ValueError):
        paired(dense, graph)


def test_untrusted_ledger_rejected(tmp_path):
    (tmp_path / "weighted.jsonl").write_text('{"model":"other"}\n')
    with pytest.raises(ValueError, match="checkpoint"):
        ledger(tmp_path, "weighted", set())


def test_directed_lists_and_preserved_links():
    from benchmark.specialist.governing import expand, supplement

    seeds = [f"c{i}" for i in range(12)]
    sizes = {i: 45 for i in seeds + ["parent", "item", "definition"]}
    links = [
        {"kind": "ITEM_OF", "src": "c6", "dst": "parent"},
        {"kind": "ITEM_OF", "src": "item", "dst": "c0"},
        {"kind": "USES_DEFINITION", "src": "c2", "dst": "definition"},
    ]
    selected, edges = expand(seeds, sizes, links, "governing")
    assert edges == [("c6", "ITEM_OF", "parent")]
    assert len(selected) == 12 and "item" not in selected
    narrow = seeds[:-1] + ["definition"]
    selected, edges = supplement(seeds, narrow, sizes, links)
    assert edges == [("c6", "parent")]
    assert {"c0", "c1", "c2", "definition", "c6", "parent"} <= set(selected)
    sizes["parent"] = 350
    assert supplement(seeds, narrow, sizes, links) == (narrow, [])
    assert expand(seeds, sizes, [], "governing") == (seeds, [])


def test_missing_duplicate_and_invalid_probability_rejected(tmp_path):
    import json
    from pathlib import Path

    from benchmark.run import sha
    from benchmark.specialist.model import MODELS
    from benchmark.specialist.score import __file__ as score_file

    header = {
        "model": "weighted",
        "revision": MODELS["weighted"][0],
        "runner": sha(Path(score_file).with_name("infer.py")),
        "device": "cpu",
        "jobs": "example",
    }
    row = ["key", [0.1, 0.8, 0.1]]
    for rows in (
        [],
        [row, row],
        [["key", [0.1, 0.1, 0.1]]],
        [["key", [-0.1, 0.8, 0.3]]],
    ):
        (tmp_path / "weighted.jsonl").write_text(
            json.dumps(header) + "\n" + json.dumps({"ms": 1.0, "rows": rows}) + "\n"
        )
        with pytest.raises(ValueError):
            ledger(tmp_path, "weighted", {"key"})


def test_frozen_pilot_keeps_both_models():
    import json
    from pathlib import Path

    from benchmark.specialist.model import MODELS
    from benchmark.specialist.score import ledger

    root = Path("benchmark/specialist/records/pilot")
    tags = {
        k
        for line in (root / "weighted.jsonl").read_text().splitlines()[1:]
        for k, p in json.loads(line)["rows"]
    }
    assert len(tags) == 2474
    fingerprints = [ledger(root, name, tags)[1]["jobs"] for name in MODELS]
    assert len(set(fingerprints)) == 1
