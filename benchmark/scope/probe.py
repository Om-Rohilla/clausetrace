"""Retrieve once from HydraDB per query, compare two policies on the same edges."""

import asyncio
import json
import uuid
from pathlib import Path

from graph import query
from engine import K
from scope_graph import ScopeIndex, fetch
from ..coverage import group
from ..corpus import HASH
from ..run import sha, append


async def run():
    root = Path("runs") / ("scope-retrieval-" + uuid.uuid4().hex[:8])
    root.mkdir(parents=True)
    docs, claims = group()
    manifest = dict(
        split="dev",
        corpus=HASH["dev"],
        docs=[i for i, _ in docs],
        keys=list(claims),
        files={
            f: sha(f)
            for f in [
                "scope_graph.py",
                "graph.py",
                "engine.py",
                "benchmark/scope/probe.py",
                "models/model.onnx",
                "models/tokenizer.json",
            ]
        },
    )
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(root, flush=True)
    for j, (doc, text) in enumerate(docs):
        idx = ScopeIndex(text, "scope" + uuid.uuid4().hex)
        try:
            await idx.persist()
            for key, claim in claims.items():
                order, _ = idx.rank(claim)
                dense = await idx.retrieve(order, K, "dense")
                if dense != await idx.retrieve(order, K, "disabled"):
                    raise ValueError("Disabled mismatch")
                seeds = dense["ids"]
                links = await fetch(idx.ns, idx.by, seeds)
                row = dict(
                    doc=doc,
                    key=key,
                    seeds=seeds,
                    links=links,
                    order=order,
                    sizes=idx.sizes if key == next(iter(claims)) else {},
                )
                row["neighbor"] = (await idx.retrieve(order, K, "neighbor"))["ids"]
                for mode in ["narrow", "broad"]:
                    row[mode] = idx.expand(order, seeds, links, K, mode)["ids"]
                append(root / "retrieval.jsonl", row)
        finally:
            await query("MATCH (n) WHERE n.ns = $ns DETACH DELETE n", ns=idx.ns)
        if j % 10 == 9:
            print(j + 1, flush=True)


if __name__ == "__main__":
    asyncio.run(run())
