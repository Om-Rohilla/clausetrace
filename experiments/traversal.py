"""Development-only traversal study. Inference never sees earlier predictions."""

import asyncio
import json
import sys
import time
import uuid
from pathlib import Path

import httpx

import challenger
from benchmark.corpus import HASH, load
from benchmark.reader_audit import require
from benchmark.run import append, lines, sha
from benchmark.specialist.governing import supplement
from engine import CAP, K, validate
from graph import digest, query, units
from review_reader import QWEN_DIGEST, check_revision
from scope_graph import ScopeIndex, fetch

ARCHIVES = [
    Path("benchmark/readers") / ("qwen-" + n) for n in ("pilot", "confirmation")
]
ARMS = ("dense", "narrow", "supplement")


def manifest():
    files = [
        "experiments/traversal.py",
        "graph.py",
        "engine.py",
        "scope_graph.py",
        "challenger.py",
        "review_reader.py",
        "benchmark/specialist/governing.py",
        "benchmark/corpus.py",
    ]
    for a in ARCHIVES:
        files.extend([str(a / "manifest.json"), str(a / "predictions.jsonl")])
    return {
        "split": "dev",
        "corpus": HASH["dev"],
        "digest": QWEN_DIGEST,
        "cap": CAP,
        "k": K,
        "options": challenger.OPTIONS,
        "files": {f: sha(f) for f in files},
    }


def previous():
    refs = {}
    for a in ARCHIVES:
        m = json.loads((a / "manifest.json").read_text())
        require(
            m["digest"] == QWEN_DIGEST
            and m["options"] == challenger.OPTIONS
            and m["split"] == "dev",
            "Unmatched reader",
        )
        for f, stamp in m["files"].items():
            if f.startswith("models/") and not Path(f).exists():
                continue
            require(sha(f) == stamp, "Unmatched input " + f)
        for r in lines(a / "predictions.jsonl"):
            refs[r["doc"], r["key"], r["arm"]] = r["ids"]
    require(len(refs) == 374, "Prior traces missing")
    return refs


async def retrieve(root):
    docs, claims = load("dev")
    saved = lines(root / "links.jsonl")
    for j, (d, text) in enumerate(docs[:11]):
        if j < len(saved):
            require(saved[j]["doc"] == d, "Interrupted index mismatch")
            continue
        idx = ScopeIndex(text, "reader" + uuid.uuid4().hex)
        try:
            await idx.persist()
            traces = {}
            for k, q in claims.items():
                order, _ = idx.rank(q)
                dense = await idx.retrieve(order, K, "dense")
                require(
                    dense == await idx.retrieve(order, K, "disabled"),
                    "Disabled mismatch",
                )
                traces[k] = {
                    "order": order,
                    "links": await fetch(idx.ns, idx.by, dense["ids"]),
                }
            append(
                root / "links.jsonl", {"doc": d, "sizes": idx.sizes, "traces": traces}
            )
        finally:
            await query("MATCH (n) WHERE n.ns = $ns DETACH DELETE n", ns=idx.ns)
        print("Indexed", d, flush=True)


def plan(root):
    docs, claims = load("dev")
    old = previous()
    idx = object.__new__(ScopeIndex)
    for (d, text), r in zip(docs[:11], lines(root / "links.jsonl"), strict=True):
        by = {u.id: u for u in units(text)}
        idx.sizes = r["sizes"]
        require(d == r["doc"] and by.keys() == idx.sizes.keys(), "Wrong agreement")
        for k, q in claims.items():
            t = r["traces"][k]
            seeds = idx.pack(t["order"], K)
            require(seeds == old[d, k, "dense"], "Changed seeds")
            for p in t["links"]:
                u = by[p["src"]]
                require(
                    p["dst"] in by
                    and u.start <= p["start"] < p["end"] <= u.end
                    and {p["src"], p["dst"]}.intersection(seeds),
                    "Invalid link",
                )
            narrow = idx.expand(t["order"], seeds, t["links"], K, "narrow")["ids"]
            extra, _ = supplement(seeds, narrow, idx.sizes, t["links"])
            cache = {}
            for arm, ids in [
                ("dense", seeds),
                ("graph", old[d, k, "graph"]),
                ("narrow", narrow),
                ("supplement", extra),
            ]:
                require(ids == idx.pack(ids, K), "Budget mismatch")
                passages = {i: u for i, u in by.items() if i in ids}
                body = challenger.payload("qwen", q, passages)
                stamp = digest(json.dumps(body, sort_keys=True))
                if arm in ("dense", "graph"):
                    cache.setdefault(stamp, arm)
                    if arm == "graph":
                        continue
                origin = cache.setdefault(stamp, "fresh")
                yield (
                    {
                        "doc": d,
                        "key": k,
                        "arm": arm,
                        "ids": list(passages),
                        "request": stamp,
                        "origin": origin,
                    },
                    body,
                    text,
                    q,
                    passages,
                )


async def run(root):
    root.mkdir(parents=True, exist_ok=True)
    m = manifest()
    path = root / "manifest.json"
    if path.exists():
        require(m == json.loads(path.read_text()), "Changed run")
    else:
        path.write_text(json.dumps(m, indent=2) + "\n")
    await check_revision()
    await retrieve(root)
    jobs = {
        r["request"]: (body, text, q, by)
        for r, body, text, q, by in plan(root)
        if r["origin"] == "fresh"
    }
    log = root / "fresh.jsonl"
    done = lines(log)
    require(
        [r["request"] for r in done] == list(jobs)[: len(done)], "Inconsistent prefix"
    )
    print(len(jobs), "fresh requests", len(done), "already complete", flush=True)
    async with httpx.AsyncClient(timeout=85, trust_env=False) as client:
        for index, (stamp, (body, text, q, by)) in enumerate(jobs.items()):
            if index < len(done):
                continue
            row = {
                "request": stamp,
                "raw": None,
                "error": None,
                "input_tokens": None,
                "output_tokens": None,
            }
            start = time.perf_counter()
            try:
                response = await client.post(
                    "http://127.0.0.1:11434/api/chat", json=body
                )
                response.raise_for_status()
                result = response.json()
                raw = result["message"]["content"]
                row.update(
                    input_tokens=result["prompt_eval_count"],
                    output_tokens=result["eval_count"],
                )
                row["error"] = (
                    "incomplete"
                    if result.get("done_reason") == "length"
                    else validate(raw, by, text, q).get("error")
                )
                if not row["error"]:
                    row["raw"] = raw
            except (httpx.HTTPError, KeyError, ValueError):
                row["error"] = "provider"
            row["ms"] = round(1000 * (time.perf_counter() - start), 2)
            append(log, row)
            if (index + 1) % 10 == 0:
                print(index + 1, flush=True)
            if row["error"] == "provider":
                raise RuntimeError("Provider unavailable")


if __name__ == "__main__":
    asyncio.run(run(Path(sys.argv[1])))
