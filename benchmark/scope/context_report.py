"""Replay secondary controls. Reconstruct passage sets from saved eligible pairs."""

import argparse
import json
from pathlib import Path

import engine
from graph import units
from ..coverage import group
from ..reader_audit import require
from ..report import hits
from ..run import lines, sha
from .context import PROBE, METHODS, pairs, rerank


def score(root):
    m = json.loads((root / "manifest.json").read_text())
    for f, h in m["files"].items():
        if f.startswith("models/") and not Path(f).exists():
            continue
        require(sha(f) == h, "Changed source " + f)
    docs, claims = group()
    gold = {
        d["id"]: d
        for d in json.loads(Path("data/contract-nli/dev.json").read_text())["documents"]
    }
    probe = lines(PROBE)
    records = lines(root / "retrieval.jsonl")
    require(len(records) == len(probe) == 850, "Unexpected row count")
    scores = {
        m: {
            "changed": 0,
            "complete": 0,
            "missed": 0,
            "better": 0,
            "worse": 0,
            "recall": 0.0,
        }
        for m in (*METHODS, "frontier_uncapped")
    }
    idx = object.__new__(engine.Index)
    count = 0
    for row, base, (doc, text, key) in zip(
        records, probe, ((d, t, k) for d, t in docs for k in claims)
    ):
        require(
            row["doc"] == base["doc"] == doc and row["key"] == base["key"] == key,
            "Wrong claim",
        )
        if key == next(iter(claims)):
            idx.sizes = base["sizes"]
            by = {u.id: u for u in units(text)}
        seeds = base["seeds"]
        spans = gold[doc]["annotation_sets"][0]["annotations"][key]["spans"]
        dense = hits(gold[doc], spans, by, seeds)
        count += bool(spans)
        for name, result in scores.items():
            if name == "frontier_uncapped":
                ids = set(seeds).union(b for a, b in pairs(base, "linked"))
            else:
                eligible = row[name]["eligible"]
                valid = set(pairs(base, name))
                require(
                    all(
                        (a, b) in valid and row["cutoff"] < s <= 1.00001
                        for s, a, b in eligible
                    ),
                    "Invalid pair score",
                )
                ids = rerank(idx, seeds, eligible)
                require(
                    ids == row[name]["ids"] and idx.pack(ids, engine.K) == ids,
                    "Changed ranking",
                )
            result["changed"] += set(ids) != set(seeds)
            if spans:
                got = hits(gold[doc], spans, by, ids)
                result["complete"] += len(got) == len(spans)
                result["missed"] += not got
                result["better"] += len(got) > len(dense)
                result["worse"] += len(got) < len(dense)
                result["recall"] += len(got) / len(spans)
    for result in scores.values():
        result["recall"] /= count
    return {"n": count, "scores": scores, "sha256": sha(root / "retrieval.jsonl")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    result = score(args.root)
    path = args.root / "summary.json"
    if args.write:
        path.write_text(json.dumps(result, indent=2) + "\n")
    require(json.loads(path.read_text()) == result, "Changed scores")
    print(json.dumps(result, indent=2))
