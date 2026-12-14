"""Replay only development retrievals. No evaluation annotations or earlier answers."""

import asyncio
import json
import sys
import time
from pathlib import Path

import httpx

import challenger
from benchmark.corpus import HASH, load
from benchmark.reader_audit import require
from benchmark.run import append, lines, sha
from engine import CAP, K, validate
from graph import digest, units
from review_reader import QWEN_DIGEST, check_revision

INSTRUCTION = """Read the following agreement as a set of rules. Bracketed IDs mark the sources.
Blank lines separate nonconsecutive passages. Restore the governing verb of a list item
from its introduction if present. Trace any cross-reference to the section actually provided.
Check whether the same party, time and object are covered. Before deciding, look for a
qualification anywhere in the supplied text that limits or reverses your reading.
Example: "Deliveries are barred except: (a) sealed parcels on Friday." This entails that
some deliveries are allowed, contradicts a complete ban, and says nothing about insurance.
When an introduction and a qualifying item jointly establish a conclusion, cite BOTH.
Never invent missing text or cite the example. Return only the requested JSON."""
ARMS = ("dense", "graph")


def inputs(stage):
    require(stage in ("pilot", "confirmation"), "Only predefined development groups")
    docs, claims = load("dev")
    group = docs[:3] if stage == "pilot" else docs[3:11]
    traces = {}
    for r in lines(Path("benchmark/readers") / ("qwen-" + stage) / "predictions.jsonl"):
        key = (r["doc"], r["key"], r["arm"])
        require(
            key not in traces and r["version"] == digest(dict(group)[r["doc"]]),
            "Wrong trace",
        )
        traces[key] = (r["ids"], r["seeds"], r["context"])
    for d, text in group:
        by = {u.id: u for u in units(text)}
        for k, q in claims.items():
            dense = traces[d, k, "dense"][0]
            for arm in ARMS:
                ids, seeds, n = traces.pop((d, k, arm))
                require(
                    dense == seeds and len(set(ids)) == len(ids) <= K and n <= CAP,
                    "Invalid retrieval",
                )
                passages = {i: u for i, u in by.items() if i in ids}
                require(len(ids) == len(passages), "Unknown source")
                yield d, k, arm, text, q, passages, n
    require(not traces, "Extra inputs")


def payload(q, passages):
    body = challenger.payload("qwen", q, passages)
    body["messages"][0]["content"] += "\n" + INSTRUCTION
    chunks = []
    previous = None
    for i, u in passages.items():
        ordinal = int(i[1:])
        if previous is not None and ordinal != previous + 1:
            chunks.append("")
        chunks.append(f"[{i}] {u.text}")
        previous = ordinal
    body["messages"][1]["content"] = challenger.TEMPLATE.format(q, "\n".join(chunks), q)
    return body


def plan(stage):
    items = iter(inputs(stage))
    for number, first in enumerate(items):
        second = next(items)
        previous = None
        for d, k, arm, text, q, by, n in (
            (second, first) if number % 2 else (first, second)
        ):
            body = payload(q, by)
            stamp = digest(json.dumps(body, sort_keys=True))
            yield (
                {
                    "doc": d,
                    "key": k,
                    "arm": arm,
                    "ids": list(by),
                    "context": n,
                    "request": stamp,
                    "shared": stamp == previous,
                },
                body,
                text,
                q,
                by,
            )
            previous = stamp


def manifest(stage):
    files = [
        "experiments/reading.py",
        "challenger.py",
        "review_reader.py",
        "engine.py",
        "graph.py",
        "benchmark/corpus.py",
        f"benchmark/readers/qwen-{stage}/predictions.jsonl",
    ]
    return {
        "stage": stage,
        "split": "dev",
        "corpus": HASH["dev"],
        "model": challenger.MODELS["qwen"],
        "digest": QWEN_DIGEST,
        "k": K,
        "cap": CAP,
        "options": challenger.OPTIONS,
        "files": {f: sha(f) for f in files},
    }


async def run(stage, root):
    work = list(plan(stage))
    root.mkdir(parents=True, exist_ok=True)
    path = root / "manifest.json"
    m = manifest(stage)
    if path.exists():
        require(json.loads(path.read_text()) == m, "Changed run")
    else:
        path.write_text(json.dumps(m, indent=2) + "\n")
    log = root / "calls.jsonl"
    done = lines(log)
    require(len(done) < len(work), "Already complete")
    for row, (expected, *_) in zip(done, work):
        require(all(row[k] == v for k, v in expected.items()), "Prefix mismatch")
    await check_revision()
    print(
        stage,
        len(work),
        sum(not r["shared"] for r, *_ in work),
        "fresh calls",
        flush=True,
    )
    async with httpx.AsyncClient(timeout=85, trust_env=False) as client:
        for idx, (r, body, text, q, by) in enumerate(work[len(done) :], len(done)):
            if r["shared"]:
                r.update(
                    raw=done[-1]["raw"],
                    error=done[-1]["error"],
                    ms=0,
                    input_tokens=0,
                    output_tokens=0,
                )
            else:
                start = time.perf_counter()
                r.update(raw=None, error=None, input_tokens=None, output_tokens=None)
                try:
                    response = await client.post(
                        "http://127.0.0.1:11434/api/chat", json=body
                    )
                    response.raise_for_status()
                    result = response.json()
                    raw = result["message"]["content"]
                    r.update(
                        input_tokens=result["prompt_eval_count"],
                        output_tokens=result["eval_count"],
                    )
                    r["error"] = (
                        "incomplete"
                        if result.get("done_reason") == "length"
                        else validate(raw, by, text, q).get("error")
                    )
                    if not r["error"]:
                        r["raw"] = raw
                except (httpx.HTTPError, KeyError, ValueError):
                    r["error"] = "provider"
                r["ms"] = round((time.perf_counter() - start) * 1000, 2)
            append(log, r)
            done.append(r)
            if (idx + 1) % 17 == 0:
                print(idx + 1, "rows", flush=True)
            if r["error"] == "provider":
                raise RuntimeError("Provider unavailable")


if __name__ == "__main__":
    asyncio.run(run(sys.argv[1], Path(sys.argv[2])))
