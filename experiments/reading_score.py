"""Offline audit and scorer for the paired reading experiment."""

import json
import sys
from pathlib import Path

import numpy as np

from benchmark.reader_audit import require
from benchmark.report import hits, stats
from benchmark.run import lines
from benchmark.specialist.score import paired
from engine import LABELS, validate
from graph import units

from .reading import ARMS, manifest, plan


def audit(root, stage):
    require(
        json.loads((root / "manifest.json").read_text()) == manifest(stage),
        "Manifest drift",
    )
    rows = lines(root / "calls.jsonl")
    work = list(plan(stage))
    require(
        len(rows) == len(work) == (102 if stage == "pilot" else 272),
        "Missing decisions",
    )
    for i, (row, (expected, _, text, q, by)) in enumerate(zip(rows, work)):
        require(all(row[k] == v for k, v in expected.items()), "Trace mismatch")
        if row["shared"]:
            require(
                i % 2 == 1
                and all(row[k] == rows[i - 1][k] for k in ["raw", "error", "request"])
                and row["ms"] == row["input_tokens"] == row["output_tokens"] == 0,
                "Unexpected duplicate",
            )
        else:
            require(
                row["ms"] > 0
                and (
                    row["error"] == "provider"
                    or (row["input_tokens"] > 0 and row["output_tokens"] > 0)
                ),
                "Missing usage",
            )
        if row["error"]:
            require(row["raw"] is None, "Invalid output")
            row.update(label=None, cite=[])
        else:
            answer = validate(row["raw"], by, text, q)
            require("error" not in answer, "Invalid citation")
            row.update(answer)
    return rows


def score(root, stage):
    rows = audit(root, stage)
    gold = {
        d["id"]: d
        for d in json.loads(Path("data/contract-nli/dev.json").read_text())["documents"]
    }
    docs = list(dict.fromkeys(r["doc"] for r in rows))
    sources = {i: {u.id: u for u in units(gold[i]["text"])} for i in docs}
    outcomes = {}
    data = {}
    evidence = {}
    for arm in ARMS:
        rows_a = [r for r in rows if r["arm"] == arm]
        cm = [[0] * 4 for _ in LABELS]
        recall = []
        citations = []
        correctness = {}
        for r in rows_a:
            i, k = r["doc"], r["key"]
            d = gold[i]
            ann = d["annotation_sets"][0]["annotations"][k]
            spans = ann["spans"]
            y = LABELS.index(ann["choice"])
            pred = LABELS.index(r["label"]) if r["label"] else 3
            cm[y][pred] += 1
            correctness[i, k] = (pred, int(pred == y))
            got = hits(d, spans, sources[i], r["ids"])
            cited = hits(d, spans, sources[i], r["cite"])
            evidence[i, k, arm] = (got, cited, r)
            if spans:
                recall.append(len(got) / len(spans))
                citations.append(len(cited) / len(spans))
        require(len(correctness) == 17 * len(docs), "Duplicate")
        outcomes[arm] = correctness
        data[arm] = {
            **stats(cm),
            "correct": sum(ok for _, ok in correctness.values()),
            "total": len(correctness),
            "invalid": sum(row[3] for row in cm),
            "evidence_n": len(recall),
            "recall": float(np.mean(recall)),
            "citation_recall": float(np.mean(citations)),
        }
    changes = []
    for i, k in outcomes["dense"]:
        old, _oc, d = evidence[i, k, "dense"]
        new, nc, g = evidence[i, k, "graph"]
        if d["request"] == g["request"]:
            require(d["label"] == g["label"], "Shared labels diverged")
            continue
        changes.append(
            {
                "doc": i,
                "key": k,
                "dense": d["label"],
                "graph": g["label"],
                "added": sorted(set(g["ids"]) - set(d["ids"])),
                "recovered": sorted(new - old),
                "lost": sorted(old - new),
                "cited_recoveries": sorted((new - old) & nc),
                "delta": outcomes["graph"][i, k][1] - outcomes["dense"][i, k][1],
            }
        )
    better = [c for c in changes if len(c["recovered"]) > len(c["lost"])]
    fresh = [r for r in rows if not r["shared"]]
    result = {
        "stage": stage,
        "arms": data,
        "paired": paired(outcomes["dense"], outcomes["graph"]),
        "changed_inputs": len(changes),
        "better_evidence": len(better),
        "corrected_with_better_evidence": sum(c["delta"] == 1 for c in better),
        "regressed_with_better_evidence": sum(c["delta"] == -1 for c in better),
        "cited_new_gold": sum(bool(c["cited_recoveries"]) for c in changes),
        "fresh_calls": len(fresh),
        "usage": {
            k: round(sum(r[k] or 0 for r in fresh), 2)
            for k in ("ms", "input_tokens", "output_tokens")
        },
        "changes": changes,
    }
    if stage == "pilot":
        original = json.loads(
            Path("benchmark/readers/qwen-pilot/summary.json").read_text()
        )
        a, b = data["dense"]["correct"], data["graph"]["correct"]
        result["advance"] = bool(
            a >= 41
            and b >= 42
            and b > a
            and (
                a > 41
                or b > 42
                or data["graph"]["citation_recall"]
                > original["graph"]["citation_recall"]
            )
        )
    return result


if __name__ == "__main__":
    stage, folder, mode = sys.argv[1:]
    root = Path(folder)
    output = score(root, stage)
    path = root / "report.json"
    report = json.dumps(output, indent=2, allow_nan=False) + "\n"
    if mode == "write" and not path.exists():
        path.write_text(report)
    else:
        require(path.read_text() == report, "Report changed")
    print(json.dumps({k: v for k, v in output.items() if k != "changes"}, indent=2))
