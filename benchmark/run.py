"""Serial alternating calls. Every fresh invocation writes a new immutable protocol."""

from pathlib import Path
import asyncio, os, sys, json, hashlib, time, uuid, platform, datetime
import httpx
import engine as e
from .corpus import HASH, load


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def manifest(split, docs, claims):
    tags = httpx.get("http://127.0.0.1:11434/api/tags").json()["models"]
    model = next(t["digest"] for t in tags if t["name"] == e.MODEL)
    if not model.startswith("357c53fb659c"):
        raise ValueError("Unexpected Ollama model revision")
    paths = [
        "engine.py",
        "graph.py",
        "requirements.txt",
        "compose.yaml",
        "models/model.onnx",
        "models/tokenizer.json",
        "benchmark/run.py",
        "benchmark/corpus.py",
        "benchmark/report.py",
    ]
    return dict(
        split=split,
        corpus=HASH[split],
        docs=[i for i, _ in docs],
        keys=list(claims),
        model=e.MODEL,
        digest=model,
        ollama=httpx.get("http://127.0.0.1:11434/api/version").json()["version"],
        python=platform.python_version(),
        files={p: sha(p) for p in paths},
        options=e.OPTIONS,
        cap=e.CAP,
        template=e.digest(e.SYSTEM + e.TEMPLATE + json.dumps(e.SCHEMA)),
        k=e.K,
        concurrency=1,
        retries=0,
        bootstrap_seed=42,
        arms=["dense", "graph", "neighbor", "dense4", "dense12"]
        if split == "dev"
        else ["dense", "graph"],
        pricing="All local, API USD 0. Hardware, power and time unpriced.",
        method="one hop, top 3, at most two additions, after first two seeds",
    )


def lines(path):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]


def append(path, row):
    with path.open("a") as f:
        f.write(json.dumps(row, separators=(",", ":")) + "\n")
        f.flush()
        os.fsync(f.fileno())


async def main(split):
    docs, claims = load(split)
    if split == "dev":
        docs = docs[:3]
    protocol = manifest(split, docs, claims)
    resume = os.environ.get("RESUME")
    root = Path("runs") / (resume or f"{split}-{uuid.uuid4().hex[:10]}")
    frozen = root / "manifest.json"
    if resume:
        if root.parent != Path("runs") or json.loads(frozen.read_text()) != protocol:
            raise ValueError("Resume protocol differs")
    else:
        root.mkdir(parents=True)
        frozen.write_text(json.dumps(protocol, indent=2) + "\n")
    ledger = root / "predictions.jsonl"
    done = {(r["doc"], r["key"], r["arm"]) for r in lines(ledger)}
    print(root, sha(frozen), len(done), "already complete", flush=True)
    start = time.perf_counter()
    # Warm the tokenizer, encoder, model and HTTP path outside the timed sample.
    warm = e.Index("The seller must deliver equipment on Friday.", "warm")
    result = await warm.answer("Equipment is due Friday.", "dense")
    if result["error"] == "provider":
        raise RuntimeError("Local model unavailable")
    append(
        root / "overhead.jsonl",
        dict(
            time=datetime.datetime.now(datetime.UTC).isoformat(),
            warm_ms=1000 * (time.perf_counter() - start),
            input=result["input_tokens"],
            output=result["output_tokens"],
        ),
    )
    arms = protocol["arms"]
    for j, (doc, text) in enumerate(docs):
        if all((doc, key, a) in done for key in claims for a in arms):
            continue
        t = time.perf_counter()
        idx = e.Index(text, "run" + uuid.uuid4().hex)
        dense_ms = 1000 * (time.perf_counter() - t)
        t = time.perf_counter()
        await idx.persist()
        append(
            root / "overhead.jsonl",
            dict(
                doc=doc,
                embedding_ms=dense_ms,
                graph_ms=1000 * (time.perf_counter() - t),
                tokens=sum(idx.sizes.values()),
                edges=idx.count,
                warnings=idx.warnings,
            ),
        )
        for i, (key, claim) in enumerate(claims.items()):
            if split == "dev":
                ranks, _ = idx.rank(claim)
                assert await idx.retrieve(ranks, mode="dense") == await idx.retrieve(
                    ranks, mode="disabled"
                )
            for arm in arms if (i + j) % 2 == 0 else reversed(arms):
                if (doc, key, arm) in done:
                    continue
                mode, k = (
                    ("dense", int(arm[5:]))
                    if arm.startswith("dense") and arm != "dense"
                    else (arm, e.K)
                )
                r = await idx.answer(claim, mode, k)
                append(ledger, dict(doc=doc, key=key, arm=arm, **r))
                if r["error"] == "provider":
                    raise RuntimeError(
                        "Provider failed. Failure retained. Restore and resume."
                    )
        print(doc, round(time.perf_counter() - start, 1), "s elapsed", flush=True)
    from .report import report

    report(root)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
