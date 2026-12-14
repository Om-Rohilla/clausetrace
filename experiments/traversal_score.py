"""Score after retrieval and inference, exactly one answer per arm per claim."""

import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

from benchmark.reader_audit import require
from benchmark.report import hits, stats
from benchmark.run import lines
from benchmark.specialist.score import paired
from engine import LABELS, validate
from graph import units

from .traversal import ARCHIVES, ARMS, manifest, plan


def materialize(root):
    require(
        json.loads((root / "manifest.json").read_text()) == manifest(),
        "Protocol mismatch",
    )
    old = {
        (r["doc"], r["key"], r["arm"]): r
        for a in ARCHIVES
        for r in lines(a / "predictions.jsonl")
    }
    calls = lines(root / "fresh.jsonl")
    fresh = {r["request"]: r for r in calls}
    require(len(fresh) == len(calls), "Duplicate response")
    answers = {}
    required = {}
    for r, _, text, q, by in plan(root):
        d, k, a = r["doc"], r["key"], r["arm"]
        stamp = r["request"]
        if r["origin"] == "fresh":
            required[stamp] = None
            require(stamp in fresh, "Incomplete responses")
            response = fresh[stamp]
        else:
            response = old[d, k, r["origin"]]
            require(set(response["ids"]) == set(by), "Archive mismatch")
        if response["error"]:
            require(not response.get("raw"), "Rejected response has raw output")
            r.update(label=None, cite=[], error=response["error"])
        else:
            output = validate(response["raw"], by, text, q)
            require("error" not in output, "Unverified decision")
            if r["origin"] != "fresh":
                require(
                    response["label"] == output["label"]
                    and response["cite"] == output["cite"],
                    "Archived verdict mismatch",
                )
            r.update(**output, error=None)
        require((d, k, a) not in answers, "Duplicate decision")
        answers[d, k, a] = r
    require(
        list(required) == list(fresh) and len(answers) == 561, "Unexpected coverage"
    )
    return answers, calls


def score(root):
    answers, calls = materialize(root)
    gold = {
        d["id"]: d
        for d in json.loads(Path("data/contract-nli/dev.json").read_text())["documents"]
    }
    docs = list(dict.fromkeys(i for i, _, _ in answers))
    by = {i: {u.id: u for u in units(gold[i]["text"])} for i in docs}
    outcomes = {}
    evidence = {}
    results = {}
    for arm in ARMS:
        cm = [[0] * 4 for _ in LABELS]
        origins = Counter()
        correct = {}
        coverage = []
        cited = []
        for (d, k, a), r in answers.items():
            if a != arm:
                continue
            ann = gold[d]["annotation_sets"][0]["annotations"][k]
            y = LABELS.index(ann["choice"])
            pred = LABELS.index(r["label"]) if r["label"] else 3
            cm[y][pred] += 1
            correct[d, k] = (pred, int(pred == y))
            origins[r["origin"]] += 1
            spans = ann["spans"]
            found = hits(gold[d], spans, by[d], r["ids"])
            used = hits(gold[d], spans, by[d], r["cite"])
            evidence[d, k, a] = (found, used)
            if spans:
                coverage.append(len(found) / len(spans))
                cited.append(len(used) / len(spans))
        outcomes[arm] = correct
        results[arm] = {
            **stats(cm),
            "total": len(correct),
            "correct": sum(v for _, v in correct.values()),
            "invalid": sum(c[3] for c in cm),
            "origins": dict(origins),
            "evidence_n": len(coverage),
            "recall": float(np.mean(coverage)),
            "citation_recall": float(np.mean(cited)),
        }
    comparisons = {}
    for arm in ARMS[1:]:
        changes = []
        for d, k in outcomes["dense"]:
            a = answers[d, k, "dense"]
            b = answers[d, k, arm]
            if a["request"] == b["request"]:
                require(
                    a["label"] == b["label"] and a["cite"] == b["cite"],
                    "Identical inputs diverged",
                )
                continue
            base, _ = evidence[d, k, "dense"]
            new, cites = evidence[d, k, arm]
            added = set(b["ids"]) - set(a["ids"])
            changes.append(
                {
                    "doc": d,
                    "key": k,
                    "dense": a["label"],
                    "other": b["label"],
                    "delta": outcomes[arm][d, k][1] - outcomes["dense"][d, k][1],
                    "added": sorted(added),
                    "cited_additions": sorted(added.intersection(b["cite"])),
                    "recovered": sorted(new - base),
                    "displaced": sorted(base - new),
                    "cited_recoveries": sorted((new - base) & cites),
                }
            )
        comparisons[arm] = {
            **paired(outcomes["dense"], outcomes[arm]),
            "changed_inputs": len(changes),
            "cited_additions": sum(bool(r["cited_additions"]) for r in changes),
            "recovered_any": sum(bool(r["recovered"]) for r in changes),
            "cited_recoveries": sum(bool(r["cited_recoveries"]) for r in changes),
            "changes": changes,
        }
    return {
        "arms": results,
        "against_dense": comparisons,
        "fresh_calls": len(calls),
        "fresh_usage": {
            k: round(sum(r[k] or 0 for r in calls), 2)
            for k in ("input_tokens", "output_tokens", "ms")
        },
    }


if __name__ == "__main__":
    folder, mode = sys.argv[1:]
    root = Path(folder)
    output = score(root)
    path = root / "report.json"
    rendered = json.dumps(output, indent=2, allow_nan=False) + "\n"
    if mode == "write" and not path.exists():
        path.write_text(rendered)
    else:
        require(path.read_text() == rendered, "Changed summary")
    for a, m in output["arms"].items():
        print(a, m)
    for a, m in output["against_dense"].items():
        print(a, {k: v for k, v in m.items() if k != "changes"})
    print(output["fresh_calls"], output["fresh_usage"])
