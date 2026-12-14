"""Separate reader variation from changed evidence. Never remove rows from reported accuracy."""

import json
from pathlib import Path

import challenger
import graph

from ..corpus import load
from ..reader_audit import require
from ..run import lines
from .run import group


def compare(root, docs, claims, changes):
    units = {d: {u.id: u for u in graph.units(text)} for d, text in docs}
    versions = {d: graph.digest(t) for d, t in docs}
    rows = lines(root / "predictions.jsonl")
    pairs = {(r["doc"], r["key"], r["arm"]): r for r in rows}
    require(len(pairs) == len(rows) == len(docs) * len(claims) * 2, "Incomplete pairs")
    delta = {(r["doc"], r["key"]): r["delta"] for r in json.loads(changes.read_text())}
    out = {
        k: dict(total=0, label_differences=0, wins=0, losses=0, ties=0)
        for k in ("same", "different")
    }
    for d, _ in docs:
        for k, claim in claims.items():
            a, b = (pairs[d, k, arm] for arm in ("dense", "graph"))
            require(a["version"] == b["version"] == versions[d], "Different source")
            requests = [
                challenger.payload(
                    "qwen", claim, {i: u for i, u in units[d].items() if i in r["ids"]}
                )
                for r in (a, b)
            ]
            bucket = out["same" if requests[0] == requests[1] else "different"]
            bucket["total"] += 1
            bucket["label_differences"] += a["label"] != b["label"]
            bucket[{1: "wins", -1: "losses", 0: "ties"}[delta.get((d, k), 0)]] += 1
    return out


def main():
    docs, claims = load("dev")
    base = Path("benchmark/readers")
    study = Path("benchmark/scope/records")
    for stage, block in [("qwen-pilot", docs[:3]), ("qwen-confirmation", docs[3:11])]:
        folder = base / stage
        print(stage, compare(folder, block, claims, folder / "changes.json"))
    print("scope", compare(study / "answers", *group(), study / "changes.json"))


if __name__ == "__main__":
    main()
