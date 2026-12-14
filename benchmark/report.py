"""Only the offline scorer can look up choices and evidence."""

from collections import Counter
from pathlib import Path
import json, sys
import numpy as np
from graph import units
from engine import LABELS
from .corpus import load


def hits(doc, gold, by, ids):
    intervals = [(by[i].start, by[i].end) for i in ids]
    out = set()
    for n in gold:
        a, b = doc["spans"][n]
        if sum(max(0, min(b, v) - max(a, u)) for u, v in intervals) * 2 >= b - a:
            out.add(n)
    return out


def stats(matrix):
    cm = np.array(matrix)
    tp = cm[:, :3].diagonal()
    denom = cm.sum(axis=1) + cm[:, :3].sum(axis=0)
    return dict(
        accuracy=tp.sum() / cm.sum(),
        macro_f1=np.mean(2 * tp / np.maximum(1, denom)),
        confusion=matrix,
        classes=cm.sum(axis=1).tolist(),
    )


def report(root):
    m = json.loads((root / "manifest.json").read_text())
    split = m["split"]
    load(split)
    docs = {
        d["id"]: d
        for d in json.load(open(f"data/contract-nli/{split}.json"))["documents"]
        if d["id"] in m["docs"]
    }
    by = {i: {u.id: u for u in units(d["text"])} for i, d in docs.items()}
    rows = [
        json.loads(line)
        for line in (root / "predictions.jsonl").read_text().splitlines()
    ]
    ledger = {(r["doc"], r["key"], r["arm"]): r for r in rows}
    if len(rows) != len(ledger):
        raise ValueError("Duplicate record")
    out = {}
    pairs = {}
    for arm in m["arms"]:
        cm = [[0] * 4 for _ in LABELS]
        retrieval = []
        citations = []
        durations = []
        errs = Counter()
        tokens = Counter()
        for i, d in docs.items():
            for key in m["keys"]:
                ann = d["annotation_sets"][0]["annotations"][key]
                r = ledger.get((i, key, arm), {})
                gold = ann["choice"]
                label = r.get("label")
                cm[LABELS.index(gold)][
                    LABELS.index(label) if label in LABELS else 3
                ] += 1
                if r:
                    durations.append(r["ms"])
                    tokens.update(
                        {
                            t: r[t] or 0
                            for t in (
                                "query_tokens",
                                "input_tokens",
                                "output_tokens",
                                "attempts",
                            )
                        }
                    )
                if not label:
                    errs[r.get("error", "missing")] += 1
                ev = ann["spans"]
                found = hits(d, ev, by[i], r.get("ids", []))
                if ev:
                    retrieval.append(len(found) / len(ev))
                    citations.append(
                        len(hits(d, ev, by[i], r.get("cite", []))) / len(ev)
                    )
                pairs.setdefault((i, key), {})[arm] = (int(label == gold), found)
        out[arm] = dict(
            **stats(cm),
            n=len(durations),
            errors=dict(errs),
            tokens=dict(tokens),
            evidence_n=len(retrieval),
            recall=np.mean(retrieval),
            citation_recall=np.mean(citations),
            mean_ms=np.mean(durations) if durations else None,
            percentiles=np.percentile(durations, [50, 95]).tolist()
            if durations
            else None,
        )
    diffs = []
    changes = []
    for (i, key), p in pairs.items():
        a, b = p["dense"], p["graph"]
        diffs.append(b[0] - a[0])
        if a != b:
            changes.append(
                dict(
                    doc=i,
                    key=key,
                    delta=diffs[-1],
                    recovered=sorted(b[1] - a[1]),
                    lost=sorted(a[1] - b[1]),
                )
            )
    cluster = np.array(diffs).reshape(len(docs), -1).mean(axis=1)
    boots = np.random.default_rng(42).choice(cluster, (5000, len(docs))).mean(axis=1)
    out["paired"] = dict(
        wins=diffs.count(1),
        losses=diffs.count(-1),
        ties=diffs.count(0),
        delta_pp=100 * np.mean(diffs),
        ci_pp=np.percentile(boots * 100, [2.5, 97.5]).tolist(),
    )
    timing = [json.loads(x) for x in (root / "overhead.jsonl").read_text().splitlines()]
    out["ingestion"] = {
        k: sum(t.get(k, 0) for t in timing)
        for k in ("embedding_ms", "graph_ms", "tokens", "edges", "warm_ms")
    }
    out["complete"] = len(rows) == len(pairs) * len(m["arms"])
    (root / "changes.json").write_text(json.dumps(changes, indent=2))
    (root / "summary.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out))


if __name__ == "__main__":
    for path in (
        [Path(sys.argv[1])]
        if len(sys.argv) > 1
        else sorted(Path("runs").glob("*/manifest.json"))
    ):
        report(path.parent if path.is_file() else path)
