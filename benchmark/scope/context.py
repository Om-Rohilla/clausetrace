"""Development-only pair reranking. All graph inputs are persisted HydraDB traces."""

import argparse
import json
import time
import uuid
from itertools import groupby
from pathlib import Path

import numpy as np

import engine
from ..coverage import group
from ..run import append, lines, sha

PROBE = Path("benchmark/scope/records/probe/retrieval.jsonl")
METHODS = ("adjacent", "linked")


def pairs(row, method):
    seeds = set(row["seeds"])
    if method == "linked":
        edges = [(p["src"], p["dst"]) for p in row["links"]]
    elif method == "adjacent":
        edges = [(f"c{i}", f"c{i + 1}") for i in range(len(row["order"]) - 1)]
    else:
        raise ValueError(method)
    return sorted(
        {
            (a, b) if a in seeds else (b, a)
            for a, b in edges
            if (a in seeds) != (b in seeds)
        }
    )


def rerank(idx, seeds, scored):
    selected = seeds[:]
    anchors = set(seeds[:2])
    extra = []
    for score, seed, target in sorted(scored, key=lambda r: (-r[0], r[1], r[2])):
        if seed not in selected or target in selected or len(extra) >= 3:
            continue
        protected = anchors | {seed}
        ids = idx.pack(
            [i for i in seeds if i in protected] + extra + [target] + seeds, engine.K
        )
        if (
            protected.union(extra, [target]) <= set(ids)
            and len(set(seeds) - set(ids)) <= 3
        ):
            anchors = protected
            selected = ids
            extra.append(target)
    return selected


def passages(idx, edge):
    return "\n".join(
        idx.by[i].text for i in sorted(edge, key=lambda k: idx.by[k].start)
    )


def run():
    docs, claims = group()
    root = Path("runs") / ("scope-pairs-" + uuid.uuid4().hex[:8])
    root.mkdir(parents=True)
    print(root, flush=True)
    files = [
        "benchmark/scope/context.py",
        "engine.py",
        "graph.py",
        "models/model.onnx",
        "models/tokenizer.json",
        str(PROBE),
    ]
    manifest = dict(
        files={p: sha(p) for p in files},
        threshold=6,
        limit=3,
        k=engine.K,
        cap=engine.CAP,
        split="dev",
    )
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    start = time.monotonic()
    queries, _ = engine.embed([engine.PREFIX + v for v in claims.values()])
    for i, (d, rows) in enumerate(groupby(lines(PROBE), key=lambda r: r["doc"])):
        rows = list(rows)
        if d != docs[i][0] or [r["key"] for r in rows] != list(claims):
            raise ValueError("Different agreement or claim order")
        idx = engine.Index(docs[i][1], "offline")
        edges = sorted({e for r in rows for mode in METHODS for e in pairs(r, mode)})
        tok, _ = engine.runtime()
        available = [e for e in edges if len(tok.encode(passages(idx, e)).ids) <= 512]
        vectors = {}
        if available:
            matrix, _ = engine.embed([passages(idx, e) for e in available])
            vectors = dict(zip(available, matrix))
        for row, q in zip(rows, queries):
            seeds = row["seeds"]
            scores = dict(zip(idx.by, idx.matrix @ q))
            cutoff = float(scores[seeds[min(len(seeds), 6) - 1]])
            output = dict(doc=d, key=row["key"], cutoff=cutoff)
            for method in METHODS:
                eligible = []
                for a, b in pairs(row, method):
                    vec = vectors.get((a, b))
                    if vec is not None and (similarity := float(vec @ q)) > cutoff:
                        eligible.append([similarity, a, b])
                output[method] = dict(
                    eligible=eligible, ids=rerank(idx, seeds, eligible)
                )
            append(root / "retrieval.jsonl", output)
        if i % 10 == 9:
            print(i + 1, round(time.monotonic() - start, 2), flush=True)


if __name__ == "__main__":
    argparse.ArgumentParser().parse_args()
    run()
