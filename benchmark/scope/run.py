"""A fixed eight-agreement training-split comparison. No test set entry point."""

import argparse
import asyncio
import json
import platform
import time
import uuid
from pathlib import Path
from unittest.mock import patch

import httpx

import challenger
import engine
import graph
from review_reader import QWEN_DIGEST, check_revision
from scope_graph import ScopeIndex

from ..corpus import strip
from ..run import append, lines, sha
from .prompt import SYSTEM
from .selection import score

SOURCE = Path("data/contract-nli/train.json")
TRAIN = "dbceb356cd6203b35b27be94a5fa85e499a81c34c42c89ad53060b39f0257ba5"
FILES = [
    "graph.py",
    "engine.py",
    "scope_graph.py",
    "review_reader.py",
    "challenger.py",
    "benchmark/scope/run.py",
    "benchmark/scope/selection.py",
    "benchmark/scope/prompt.py",
    "benchmark/scope/audit.py",
    "benchmark/report.py",
    "benchmark/run.py",
    "benchmark/corpus.py",
    "models/model.onnx",
    "models/tokenizer.json",
    "requirements.txt",
    "compose.yaml",
]


def group():
    if sha(SOURCE) != TRAIN:
        raise ValueError("Unexpected train file")
    docs, claims = strip(json.loads(SOURCE.read_text()))
    if len(docs) != 423 or len(claims) != 17:
        raise ValueError("Wrong training split")
    return docs[:8], claims


def protocol(docs, claims, selection):
    strategy = selection["retrieval"]["selected"]
    prompt = selection["prompt"]["selected"]
    instruction = SYSTEM if prompt == "alternate" else challenger.SYSTEM
    with httpx.Client(trust_env=False) as client:
        version = client.get("http://127.0.0.1:11434/api/version").json()["version"]
    return dict(
        split="train",
        corpus=TRAIN,
        docs=[d for d, _ in docs],
        keys=list(claims),
        arms=["dense", "graph"],
        k=engine.K,
        cap=engine.CAP,
        model=challenger.MODELS["qwen"],
        digest=QWEN_DIGEST,
        options=challenger.OPTIONS,
        ollama=version,
        python=platform.python_version(),
        system=graph.digest(instruction),
        prompt=prompt,
        strategy=strategy,
        files={name: sha(name) for name in FILES},
        bootstrap_seed=42,
        retries=0,
        concurrency=1,
        pricing="Local API USD 0. Hardware and electricity unpriced.",
    )


def sequence(docs, claims):
    for j, (doc, _) in enumerate(docs):
        for i, key in enumerate(claims):
            for arm in ("dense", "graph") if (i + j) % 2 == 0 else ("graph", "dense"):
                yield doc, key, arm


def prior(root, docs, claims):
    rows = lines(root / "predictions.jsonl")
    actual = [(r["doc"], r["key"], r["arm"]) for r in rows]
    if actual != list(sequence(docs, claims))[: len(rows)]:
        raise ValueError("Invalid partial ledger")
    return set(actual)


async def run(probe, pilot, resume):
    selection = score(probe, pilot)
    docs, claims = group()
    await check_revision()
    m = protocol(docs, claims, selection)
    root = Path("runs") / (resume or "scope-answer-" + uuid.uuid4().hex[:8])
    if root.parent != Path("runs") or not root.name.startswith("scope-answer-"):
        raise ValueError("Expected scope-answer directory name")
    frozen = root / "manifest.json"
    if resume:
        if json.loads(frozen.read_text()) != m:
            raise ValueError("Manifest changed")
    else:
        root.mkdir(parents=True)
        frozen.write_text(json.dumps(m, indent=2) + "\n")
    done = prior(root, docs, claims)
    if len(done) == 272:
        raise ValueError("Already complete")
    print(root, sha(frozen), m["strategy"], m["prompt"], len(done), flush=True)
    typ = engine.Index if m["strategy"] == "graph" else ScopeIndex
    system = SYSTEM if m["prompt"] == "alternate" else challenger.SYSTEM
    start = time.perf_counter()
    with patch.object(challenger, "SYSTEM", system):
        probe_idx = engine.Index("The vendor shall deliver goods on Friday.", "warm")
        warm = await challenger.read(
            probe_idx, "The vendor shall deliver goods on Friday.", "qwen", "dense"
        )
        if warm["error"]:
            raise RuntimeError("Warm-up failed")
        append(
            root / "overhead.jsonl",
            dict(
                warm_ms=(time.perf_counter() - start) * 1000,
                input=warm["input_tokens"],
                output=warm["output_tokens"],
            ),
        )
        for doc, text in docs:
            pending = [
                x for x in sequence(docs, claims) if x[0] == doc and x not in done
            ]
            if not pending:
                continue
            await check_revision()
            begin = time.perf_counter()
            idx = typ(text, "scope" + uuid.uuid4().hex)
            embedded = time.perf_counter()
            try:
                await idx.persist()
                append(
                    root / "overhead.jsonl",
                    dict(
                        doc=doc,
                        embedding_ms=(embedded - begin) * 1000,
                        graph_ms=(time.perf_counter() - embedded) * 1000,
                        tokens=sum(idx.sizes.values()),
                        edges=idx.count,
                    ),
                )
                for _, key, arm in pending:
                    mode = m["strategy"] if arm == "graph" else arm
                    pred = await challenger.read(idx, claims[key], "qwen", mode)
                    append(
                        root / "predictions.jsonl",
                        dict(doc=doc, key=key, arm=arm, **pred),
                    )
                    if pred["error"] == "provider":
                        raise RuntimeError(
                            "Stopped on provider error. Retain failed row on resume."
                        )
            finally:
                await graph.query(
                    "MATCH (n) WHERE n.ns = $ns DETACH DELETE n", ns=idx.ns
                )
            print(
                doc,
                round(time.perf_counter() - start, 1),
                "seconds elapsed",
                flush=True,
            )
    await check_revision()
    if protocol(docs, claims, selection) != m:
        raise ValueError("Protocol changed")
    print("Complete", sha(root / "predictions.jsonl"), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("probe", type=Path)
    p.add_argument("pilot", type=Path)
    p.add_argument("--resume")
    args = p.parse_args()
    asyncio.run(run(args.probe, args.pilot, args.resume))
