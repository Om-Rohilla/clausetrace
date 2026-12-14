"""Replay the internal comparison from saved rows without inference."""

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

import challenger
import engine
import graph
from review_reader import QWEN_DIGEST

from ..reader_audit import require
from ..report import hits, stats
from ..run import lines, sha
from .prompt import SYSTEM
from .run import FILES, SOURCE, TRAIN, group, sequence
from .selection import score


def analyze(root, selection):
    docs, claims = group()
    m = json.loads((root / "manifest.json").read_text())
    strategy = selection["retrieval"]["selected"]
    prompt = selection["prompt"]["selected"]
    require(
        m["split"] == "train"
        and m["corpus"] == TRAIN
        and m["docs"] == [d for d, _ in docs]
        and m["keys"] == list(claims)
        and m["digest"] == QWEN_DIGEST
        and m["model"] == challenger.MODELS["qwen"]
        and m["k"] == engine.K
        and m["cap"] == engine.CAP
        and m["options"] == challenger.OPTIONS
        and m["strategy"] == strategy
        and m["prompt"] == prompt
        and m["arms"] == ["dense", "graph"]
        and m["system"]
        == graph.digest(SYSTEM if prompt == "alternate" else challenger.SYSTEM),
        "Wrong comparison",
    )
    for file in FILES:
        if file.startswith("models/") and not Path(file).exists():
            continue
        require(sha(file) == m["files"][file], "Source changed " + file)
    rows = lines(root / "predictions.jsonl")
    require(
        [(r["doc"], r["key"], r["arm"]) for r in rows] == list(sequence(docs, claims)),
        "Missing, duplicate or reordered pair",
    )
    require(len(set(r["run"] for r in rows)) == len(rows), "Duplicate run identifier")
    reference = {d["id"]: d for d in json.loads(SOURCE.read_text())["documents"]}
    texts = dict(docs)
    units = {i: {u.id: u for u in graph.units(t)} for i, t in docs}
    results = {"sha256": sha(root / "predictions.jsonl")}
    outcomes = {}
    for arm in m["arms"]:
        cm = [[0] * 4 for _ in engine.LABELS]
        durations = []
        retrieval = []
        citations = []
        errors = Counter()
        tokens = Counter()
        for r in rows:
            if r["arm"] != arm:
                continue
            d, k = r["doc"], r["key"]
            require(
                r["mode"] == ("dense" if arm == "dense" else strategy)
                and r["version"] == graph.digest(texts[d]),
                "Arm mismatch",
            )
            ids = set(r["ids"])
            require(
                0 < len(ids) == len(r["ids"]) <= engine.K
                and r["context"] <= engine.CAP
                and ids <= units[d].keys()
                and r["attempts"] == 1
                and r["usd"] == 0,
                "Budget or ID mismatch",
            )
            if r["error"]:
                require(not r["label"] and not r["cite"], "Rejected result counted")
                errors[r["error"]] += 1
            else:
                verified = engine.validate(
                    r["raw"], {i: units[d][i] for i in ids}, texts[d], claims[k]
                )
                require(
                    verified == dict(label=r["label"], cite=r["cite"]),
                    "Answer mismatch",
                )
            ann = reference[d]["annotation_sets"][0]["annotations"][k]
            correct = r["label"] == ann["choice"]
            cm[engine.LABELS.index(ann["choice"])][
                engine.LABELS.index(r["label"]) if r["label"] else 3
            ] += 1
            durations.append(r["ms"])
            tokens.update(
                {
                    key: r[key] or 0
                    for key in [
                        "input_tokens",
                        "output_tokens",
                        "query_tokens",
                        "attempts",
                    ]
                }
            )
            spans = ann["spans"]
            got = hits(reference[d], spans, units[d], r["ids"])
            if spans:
                retrieval.append(len(got) / len(spans))
                citations.append(
                    len(hits(reference[d], spans, units[d], r["cite"])) / len(spans)
                )
            outcomes.setdefault((d, k), {})[arm] = (correct, got, r)
        results[arm] = dict(
            **stats(cm),
            errors=dict(errors),
            mean_ms=np.mean(durations),
            p50_p95=np.percentile(durations, [50, 95]).tolist(),
            tokens=dict(tokens),
            evidence_n=len(retrieval),
            recall=np.mean(retrieval),
            citation_recall=np.mean(citations),
        )
    changes = []
    deltas = []
    for (d, k), pair in outcomes.items():
        left, base, a = pair["dense"]
        right, new, b = pair["graph"]
        require(
            a["ids"] == a["seeds"] == b["seeds"] and not a["paths"], "Different seeds"
        )
        added = set(b["ids"]) - set(a["ids"])
        require(
            added == set(b["added"])
            and set(b["displaced"]) == set(a["ids"]) - set(b["ids"]),
            "Trace mismatch",
        )
        for p in b["paths"]:
            u = units[d][p["src"]]
            require(
                {p["src"], p["dst"]} <= set(b["ids"])
                and u.start <= p["start"] < p["end"] <= u.end,
                "Invalid provenance",
            )
        for target in added:
            require(
                any(
                    target in (p["src"], p["dst"])
                    and {p["src"], p["dst"]}.intersection(a["ids"])
                    for p in b["paths"]
                ),
                "Unlinked passage",
            )
        delta = int(right) - int(left)
        deltas.append(delta)
        if added or delta:
            changes.append(
                dict(
                    doc=d,
                    key=k,
                    added=sorted(added),
                    delta=delta,
                    recovered=sorted(new - base),
                    lost=sorted(base - new),
                )
            )
    cluster = np.array(deltas).reshape(len(docs), -1).mean(axis=1)
    boots = np.random.default_rng(42).choice(cluster, (5000, len(docs))).mean(axis=1)
    results["paired"] = dict(
        n=len(deltas),
        wins=deltas.count(1),
        losses=deltas.count(-1),
        ties=deltas.count(0),
        delta_pp=np.mean(deltas) * 100,
        ci_pp=np.percentile(boots * 100, [2.5, 97.5]).tolist(),
        changed=sum(bool(c["added"]) for c in changes),
        same_input_changes=sum(not c["added"] for c in changes),
    )
    overhead = lines(root / "overhead.jsonl")
    results["ingestion"] = {
        k: sum(r.get(k, 0) for r in overhead)
        for k in ["warm_ms", "embedding_ms", "graph_ms", "edges", "tokens"]
    }
    return results, changes


def audit(root, write=False):
    selection = score(root / "probe", root / "pilot")
    result, changes = analyze(root / "answers", selection)
    for name, data in [
        ("selection", selection),
        ("summary", result),
        ("changes", changes),
    ]:
        path = root / (name + ".json")
        if write:
            path.write_text(json.dumps(data, indent=2) + "\n")
        require(json.loads(path.read_text()) == data, "Mismatched " + name)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    audit(args.root, args.write)
