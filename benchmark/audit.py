"""Replay stored predictions, verify provenance and independently count paired outcomes."""

from contextlib import redirect_stdout
import io, json, sys
from pathlib import Path
from graph import digest, units
from engine import LABELS
from .run import lines, sha
from .report import report
from .diagnostics import diagnostics


def check(root):
    protocol = json.loads((root / "manifest.json").read_text())
    split = protocol["split"]
    for name, expected in protocol["files"].items():
        if name.startswith("models/") and not Path(name).exists():
            continue
        if sha(name) != expected:
            raise ValueError("Protocol mismatch: " + name)
    corpus = json.loads(Path("data/contract-nli", split + ".json").read_text())
    docs = corpus["documents"][:3] if split == "dev" else corpus["documents"]
    assert [d["id"] for d in docs] == protocol["docs"]
    assert list(corpus["labels"]) == protocol["keys"]
    expected = {
        (d["id"], k): d["annotation_sets"][0]["annotations"][k]["choice"]
        for d in docs
        for k in corpus["labels"]
    }
    index = {d["id"]: {u.id: u for u in units(d["text"])} for d in docs}
    versions = {d["id"]: digest(d["text"]) for d in docs}
    seen = set()
    correct = {arm: set() for arm in protocol["arms"]}
    seeds = {}
    rows = lines(root / "predictions.jsonl")
    for r in rows:
        k = (r["doc"], r["key"])
        arm = r["arm"]
        assert (k, arm) not in seen and k in expected
        seen.add((k, arm))
        assert r["version"] == versions[k[0]] and r["context"] <= protocol["cap"]
        assert set(r["cite"]) <= set(r["ids"]) <= index[k[0]].keys()
        assert r["label"] in LABELS or (not r["label"] and r["error"])
        if r["label"] == expected[k]:
            correct[arm].add(k)
        if arm in ("dense", "graph"):
            assert r["seeds"] == seeds.setdefault(k, r["seeds"])
        if arm == "dense":
            assert r["ids"] == r["seeds"]
        if arm == "graph":
            for i in r["added"]:
                assert any(
                    i in (p["src"], p["dst"])
                    and set([p["src"], p["dst"]]) & set(r["seeds"])
                    for p in r["paths"]
                )
        for p in r["paths"]:
            u = index[k[0]][p["src"]]
            assert u.start <= p["start"] < p["end"] <= u.end
    with redirect_stdout(io.StringIO()):
        report(root)
    out = json.loads((root / "summary.json").read_text())
    n = len(expected)
    a, b = correct["dense"], correct["graph"]
    assert out["paired"]["wins"] == len(b - a) and out["paired"]["losses"] == len(a - b)
    assert out["complete"] == (len(rows) == n * len(correct))
    print(
        f"Replay {root} | {len(rows)}/{n * len(correct)} | predictions SHA256 {sha(root / 'predictions.jsonl')}"
    )
    for arm, wins in correct.items():
        m = out[arm]
        assert m["accuracy"] == len(wins) / n
        if m["n"]:
            pre = out["ingestion"]["embedding_ms"] + (
                out["ingestion"]["graph_ms"] if arm == "graph" else 0
            )
            print(
                f"{arm:10} {len(wins):4}/{n}  accuracy {m['accuracy']:.3%}  F1 {m['macro_f1']:.4f}  recall {m['recall']:.3%}  citation {m['citation_recall']:.3%}  ms mean/p50/p95 {m['mean_ms']:.1f}/{m['percentiles'][0]:.1f}/{m['percentiles'][1]:.1f}  ingestion {pre / n:.1f} ms/question  errors {m['errors']}"
            )
    print(out["paired"])
    print("Local API fees $0. Hardware and electricity unpriced.")
    diagnostics(root)
    return out


if __name__ == "__main__":
    if len(sys.argv) > 1:
        paths = [Path(sys.argv[1])]
    else:
        paths = [p.parent for p in Path("benchmark/results").glob("*/manifest.json")]
        # Score only runs which match the release. An older pilot is never silently replayed.
        if not paths:
            paths = [p.parent for p in Path("runs").glob("*/manifest.json")]
    if not paths:
        raise SystemExit("Pass RUN=runs/<id> or run make eval-dev first.")
    for root in paths:
        check(root)
