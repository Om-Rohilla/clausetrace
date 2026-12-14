"""Measure evidence coverage at the product and study budgets. No answer model."""

import asyncio
import json
import uuid
from pathlib import Path

from engine import CAP, Index
from graph import query, units

from .corpus import HASH, load
from .report import hits
from .run import append, lines, sha

BUDGETS = (3, 12)
ARMS = ("dense", "graph")


def group():
    docs, claims = load("dev")
    return docs[11:], claims


def score(root):
    docs, claims = group()
    source = json.loads(Path("data/contract-nli/dev.json").read_text())
    known = {d["id"]: d for d in source["documents"]}
    by = {i: {u.id: u for u in units(text)} for i, text in docs}
    records = lines(root / "retrieval.jsonl")
    ledger = {(r["doc"], r["claim"], r["k"], r["arm"]): r for r in records}
    if len(records) != len(ledger) or len(records) != len(docs) * len(claims) * 4:
        raise ValueError("Missing or duplicate retrieval record")
    result = {}
    for k in BUDGETS:
        measured = []
        changes = 0
        for i, _ in docs:
            doc = known[i]
            for key in claims:
                dense, graph = (ledger[i, key, k, a] for a in ARMS)
                if (
                    dense["ids"] != graph["seeds"]
                    or max(dense["context"], graph["context"]) > CAP
                ):
                    raise ValueError("Unmatched seeds or budget")
                changes += int(set(dense["ids"]) != set(graph["ids"]))
                gold = doc["annotation_sets"][0]["annotations"][key]["spans"]
                if gold:
                    measured.append(
                        [
                            len(hits(doc, gold, by[i], r["ids"])) / len(gold)
                            for r in [dense, graph]
                        ]
                    )
        vals = {
            arm: {"recall": sum(x) / len(x), "complete": x.count(1), "none": x.count(0)}
            for arm, x in zip(ARMS, zip(*measured))
        }
        result[str(k)] = dict(
            total=len(docs) * len(claims),
            evidence_cases=len(measured),
            changed=changes,
            better=sum(g > d for d, g in measured),
            worse=sum(g < d for d, g in measured),
            **vals,
        )
    return result


async def run():
    docs, claims = group()
    root = Path("runs") / ("coverage-" + uuid.uuid4().hex[:8])
    root.mkdir(parents=True)
    manifest = {
        "corpus": HASH["dev"],
        "split": "dev",
        "docs": [d for d, _ in docs],
        "claims": list(claims),
        "k": BUDGETS,
        "arms": ARMS,
        "cap": CAP,
        "answer_model": None,
        "files": {
            p: sha(p)
            for p in [
                "benchmark/coverage.py",
                "benchmark/corpus.py",
                "benchmark/report.py",
                "engine.py",
                "graph.py",
                "models/model.onnx",
                "models/tokenizer.json",
            ]
        },
    }
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(root, flush=True)
    for doc, text in docs:
        idx = Index(text, "coverage" + uuid.uuid4().hex)
        try:
            await idx.persist()
            for key, claim in claims.items():
                order, _ = idx.rank(claim)
                for k in BUDGETS:
                    for arm in ARMS:
                        trace = await idx.retrieve(order, k, arm)
                        append(
                            root / "retrieval.jsonl",
                            {
                                "doc": doc,
                                "claim": key,
                                "k": k,
                                "arm": arm,
                                **{
                                    key: trace[key]
                                    for key in ("seeds", "ids", "context", "paths")
                                },
                            },
                        )
        finally:
            await query("MATCH (n) WHERE n.ns = $ns DETACH DELETE n", ns=idx.ns)
    out = json.dumps(score(root), indent=2)
    (root / "summary.json").write_text(out + "\n")
    print(out)


if __name__ == "__main__":
    asyncio.run(run())
