"""Replay a conditional second pass and count every original case."""

import argparse
import json
from pathlib import Path

import engine
import graph
from review_reader import QWEN_DIGEST

from ..reader_audit import require
from ..report import hits, stats
from ..run import lines, sha
from .recheck import SYSTEM, inputs


def score(root):
    m = json.loads((root / "manifest.json").read_text())
    docs, claims, base, prior, selected = inputs(m["stage"])
    require(
        m["split"] == "dev"
        and m["digest"] == QWEN_DIGEST
        and m["system"] == graph.digest(SYSTEM),
        "Wrong model",
    )
    for f, h in m["files"].items():
        require(sha(f) == h, "Source changed " + f)
    updated = lines(root / "rechecks.jsonl")
    require(len(selected) == len(updated) == m["checks"], "Missing rechecks")
    source = dict(docs)
    by = {d: {u.id: u for u in graph.units(t)} for d, t in docs}
    for a, b in zip(selected, updated):
        require(
            a["run"] == b["parent"]
            and all(a[k] == b[k] for k in ["doc", "key", "ids", "arm"])
            and b["attempts"] == 1
            and b["usd"] == 0,
            "Changed inputs",
        )
        if b["error"]:
            require(not b["label"] and not b["cite"], "Rejected output counted")
        else:
            d = b["doc"]
            verified = engine.validate(
                b["raw"], {i: by[d][i] for i in b["ids"]}, source[d], claims[b["key"]]
            )
            require(
                verified == dict(label=b["label"], cite=b["cite"]),
                "Recheck output mismatch",
            )
    new = {b["parent"]: b for b in updated}
    gold = {
        d["id"]: d
        for d in json.loads(Path("data/contract-nli/dev.json").read_text())["documents"]
    }
    summary = json.loads((base / "summary.json").read_text())
    result = dict(advance=True, sha256=sha(root / "rechecks.jsonl"))
    for arm in ("dense", "graph"):
        cm = [[0] * 4 for _ in engine.LABELS]
        wins = losses = 0
        citations = []
        extra = [b for b in updated if b["arm"] == arm]
        for a in prior:
            if a["arm"] != arm:
                continue
            b = new.get(a["run"], a)
            doc = gold[a["doc"]]
            ann = doc["annotation_sets"][0]["annotations"][a["key"]]
            y = ann["choice"]
            delta = int(b["label"] == y) - int(a["label"] == y)
            wins += delta > 0
            losses += delta < 0
            cm[engine.LABELS.index(y)][
                engine.LABELS.index(b["label"]) if b["label"] else 3
            ] += 1
            if spans := ann["spans"]:
                citations.append(
                    len(hits(doc, spans, by[a["doc"]], b["cite"])) / len(spans)
                )
        metrics = stats(cm)
        if wins <= losses or metrics["macro_f1"] < summary[arm]["macro_f1"]:
            result["advance"] = False
        result[arm] = dict(
            **metrics,
            wins=wins,
            losses=losses,
            citation_recall=sum(citations) / len(citations),
            checks=len(extra),
            errors=sum(bool(b["error"]) for b in extra),
            extra={
                k: sum(b[k] or 0 for b in extra)
                for k in ["input_tokens", "output_tokens", "ms"]
            },
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = score(args.root)
    path = args.root / "summary.json"
    if args.write:
        path.write_text(json.dumps(result, indent=2) + "\n")
    require(json.loads(path.read_text()) == result, "Stale recheck report")
    print(json.dumps(result, indent=2))
