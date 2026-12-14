"""Development only. Never accept a test set, test ID or hand-picked claim."""

import argparse
import asyncio
import json
import platform
import time
import uuid
from pathlib import Path

import httpx

import challenger
import engine
from graph import query
from .corpus import HASH, load
from .report import report
from .run import append, sha

STAGES = {"pilot": slice(0, 3), "confirmation": slice(3, 11)}
FILES = [
    "engine.py",
    "graph.py",
    "challenger.py",
    "benchmark/challenge.py",
    "benchmark/run.py",
    "benchmark/corpus.py",
    "benchmark/report.py",
    "requirements.txt",
    "compose.yaml",
    "models/tokenizer.json",
    "models/model.onnx",
]


async def trial(reader, stage):
    docs, claims = load("dev")
    docs = docs[STAGES[stage]]
    model = engine.MODEL if reader == "original" else challenger.MODELS[reader]
    with httpx.Client(trust_env=False, base_url="http://127.0.0.1:11434") as client:
        models = client.get("/api/tags").json()["models"]
        revision = next(item["digest"] for item in models if item["name"] == model)
        ollama = client.get("/api/version").json()["version"]
    manifest = dict(
        split="dev",
        stage=stage,
        reader=reader,
        model=model,
        digest=revision,
        ollama=ollama,
        python=platform.python_version(),
        docs=[d for d, _ in docs],
        keys=list(claims),
        corpus=HASH["dev"],
        files={name: sha(name) for name in FILES},
        options=engine.OPTIONS if reader == "original" else challenger.OPTIONS,
        cap=engine.CAP,
        k=engine.K,
        arms=["dense", "graph"],
        concurrency=1,
        retries=0,
        bootstrap_seed=42,
        pricing="Local inference. USD 0 API cost. Hardware and power excluded.",
    )
    root = Path("runs") / f"reader-{stage}-{reader}-{uuid.uuid4().hex[:8]}"
    root.mkdir(parents=True)
    frozen = root / "manifest.json"
    frozen.write_text(json.dumps(manifest, indent=2) + "\n")
    print(root, sha(frozen), revision, flush=True)
    start = time.perf_counter()
    warm = engine.Index("The seller must deliver goods on Friday.", "warm")
    probe = await challenger.read(
        warm, "The seller must deliver goods on Friday.", reader, "dense"
    )
    print("Warm-up", probe["label"], probe["error"], probe["ms"], flush=True)
    if probe["error"] == "provider":
        raise RuntimeError("Reader unavailable")
    overhead = root / "overhead.jsonl"
    append(
        overhead,
        dict(
            warm_ms=1000 * (time.perf_counter() - start),
            input=probe["input_tokens"],
            output=probe["output_tokens"],
        ),
    )
    for j, (doc, text) in enumerate(docs):
        t = time.perf_counter()
        idx = engine.Index(text, "dev" + uuid.uuid4().hex)
        embed = 1000 * (time.perf_counter() - t)
        try:
            t = time.perf_counter()
            await idx.persist()
            append(
                overhead,
                dict(
                    doc=doc,
                    embedding_ms=embed,
                    graph_ms=1000 * (time.perf_counter() - t),
                    tokens=sum(idx.sizes.values()),
                    edges=idx.count,
                    warnings=idx.warnings,
                ),
            )
            for i, (key, claim) in enumerate(claims.items()):
                arms = manifest["arms"]
                for arm in arms if (i + j) % 2 == 0 else reversed(arms):
                    pred = await challenger.read(idx, claim, reader, arm)
                    append(
                        root / "predictions.jsonl",
                        dict(doc=doc, key=key, arm=arm, **pred),
                    )
                    if pred["error"] == "provider":
                        raise RuntimeError("Stopped on provider error. Run retained.")
            print(doc, round(time.perf_counter() - start, 1), "s elapsed", flush=True)
        finally:
            await query("MATCH (n) WHERE n.ns = $ns DETACH DELETE n", ns=idx.ns)
    if any(sha(p) != h for p, h in manifest["files"].items()):
        raise RuntimeError("Source changed during run")
    report(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("reader", choices=["original", *challenger.MODELS])
    parser.add_argument("stage", choices=STAGES)
    args = parser.parse_args()
    asyncio.run(trial(args.reader, args.stage))
