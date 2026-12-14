"""Descriptive checks only. These do not alter retrieval, labels or scores."""

from collections import Counter
from pathlib import Path
import json
from .run import lines


def diagnostics(root):
    rows = lines(root / "predictions.jsonl")
    assert len({r["run"] for r in rows}) == len(rows)
    pairs = {}
    for n, r in enumerate(rows, 1):
        if r["arm"] in {"dense", "graph"}:
            pairs.setdefault((r["doc"], r["key"]), {})[r["arm"]] = (n, r)
    changes = {
        (x["doc"], x["key"]): x for x in json.loads((root / "changes.json").read_text())
    }
    summary = Counter()
    examples = {}
    for k, pair in pairs.items():
        if len(pair) != 2:
            continue
        i, d = pair["dense"]
        j, g = pair["graph"]
        c = changes.get(k, {})
        diff = c.get("delta", 0)
        same = set(d["ids"]) == set(g["ids"])
        summary["identical_passages" if same else "changed_passages"] += 1
        if same and d["label"] != g["label"]:
            summary["different_predictions_on_same_passages"] += 1
        summary["recovered_gold_indices"] += len(c.get("recovered", []))
        summary["displaced_gold_indices"] += len(c.get("lost", []))
        if same:
            continue
        summary["changed_selection_wins"] += int(diff > 0)
        summary["changed_selection_losses"] += int(diff < 0)
        for tag, ok in [
            ("win", diff == 1),
            ("loss", diff == -1),
            ("evidence_gain", c.get("recovered")),
            ("evidence_loss", c.get("lost")),
        ]:
            if ok and tag not in examples:
                examples[tag] = dict(
                    doc=k[0],
                    key=k[1],
                    dense_line=i,
                    graph_line=j,
                    dense=d["label"],
                    graph=g["label"],
                    added=g["added"],
                    displaced=g["displaced"],
                    recovered=c.get("recovered", []),
                    lost=c.get("lost", []),
                    paths=[
                        p
                        for p in g["paths"]
                        if p["src"] in g["added"] or p["dst"] in g["added"]
                    ],
                )
    report = {"counts": summary, "first_examples_in_release_order": examples}
    (root / "diagnostics.json").write_text(json.dumps(report, indent=2) + "\n")
    print(dict(summary))
    return report


if __name__ == "__main__":
    import sys

    diagnostics(Path(sys.argv[1]))
