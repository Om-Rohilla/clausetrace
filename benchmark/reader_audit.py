"""Audit development readers independently of the original published scorer."""

import argparse
import json
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import numpy as np

from engine import CAP, K, validate
from graph import digest, units

from .challenge import STAGES
from .corpus import HASH, load
from .report import report
from .run import lines, sha


def require(value, description):
    if not value:
        raise ValueError(description)


def audit(path):
    m = json.loads((path / "manifest.json").read_text())
    require(m["split"] == "dev", "This tool only handles development runs")
    require(
        m["corpus"] == HASH["dev"] and m["cap"] == CAP and m["k"] == K,
        "Protocol changed",
    )
    docs, claims = load("dev")
    selected = docs[STAGES[m.get("stage", "pilot")]]
    require(
        [d for d, _ in selected] == m["docs"] and list(claims) == m["keys"],
        "Wrong group",
    )
    for file, h in m["files"].items():
        if file.startswith("models/") and not Path(file).exists():
            continue
        if (
            file == "challenger.py"
            and sha(file) != h
            and m.get("reader") in ("original", "gemma")
        ):
            file = "benchmark/protocol_v1/challenger.py.txt"
        require(sha(file) == h, "Protocol mismatch " + file)
    texts = dict(selected)
    by = {d: {u.id: u for u in units(text)} for d, text in selected}
    rows = lines(path / "predictions.jsonl")
    require(len(rows) == len(selected) * len(claims) * len(m["arms"]), "Incomplete run")
    require(len({r["run"] for r in rows}) == len(rows), "Duplicate run IDs")
    index = {}
    for r in rows:
        d, k, a = r["doc"], r["key"], r["arm"]
        require(d in by and k in claims and a in m["arms"], "Unknown pair")
        require((d, k, a) not in index, "Duplicate claim and arm")
        require(r["version"] == digest(texts[d]), "Source changed")
        mode, limit = {"dense4": ("dense", 4), "dense8": ("dense", 8)}.get(
            a, (a, m["k"])
        )
        require(
            r["context"] <= m["cap"]
            and set(r["ids"]) <= by[d].keys()
            and len(set(r["ids"])) == len(r["ids"]) <= limit
            and mode == r["mode"],
            "Bad context",
        )
        require(r["attempts"] == 1 and r["usd"] == 0, "Unexpected cost")
        if r["error"]:
            require(not r["label"] and not r["cite"], "Rejected answer counted")
        else:
            verified = validate(
                r["raw"], {i: by[d][i] for i in r["ids"]}, texts[d], claims[k]
            )
            require(
                verified == {"label": r["label"], "cite": r["cite"]}, "Output mismatch"
            )
        index[d, k, a] = r
    for d in by:
        for k in claims:
            dense, graph = index[d, k, "dense"], index[d, k, "graph"]
            require(dense["ids"] == dense["seeds"] == graph["seeds"], "Seed mismatch")
            for extra in set(graph["ids"]) - set(dense["ids"]):
                require(
                    any(
                        extra in (p["src"], p["dst"])
                        and {p["src"], p["dst"]}.intersection(dense["ids"])
                        for p in graph["paths"]
                    ),
                    "Missing graph edge",
                )
    with TemporaryDirectory() as tmp, redirect_stdout(StringIO()):
        for file in ["manifest.json", "predictions.jsonl", "overhead.jsonl"]:
            copyfile(path / file, Path(tmp) / file)
        report(Path(tmp))
        summary = json.loads((Path(tmp) / "summary.json").read_text())
        if (path / "changes.json").exists():
            require(
                json.loads((Path(tmp) / "changes.json").read_text())
                == json.loads((path / "changes.json").read_text()),
                "Change ledger mismatch",
            )
        require(
            summary == json.loads((path / "summary.json").read_text()), "Score mismatch"
        )
    print(path, sha(path / "predictions.jsonl"))
    for a in ["dense", "graph"]:
        x = summary[a]
        print(
            a,
            f"{round(x['accuracy'] * x['n'])}/{x['n']}  {x['accuracy']:.2%}  F1 {x['macro_f1']:.4f}  cited recall {x['citation_recall']:.2%}  {x['mean_ms']:.0f} ms",
            x["errors"],
        )
    print("Graph vs dense", summary["paired"])
    return index


def compare(old, new):
    left, right = audit(old), audit(new)
    require(
        {k for k in left if k[2] in ("dense", "graph")} == right.keys(),
        "Different groups",
    )
    reference = json.loads(Path("data/contract-nli/dev.json").read_text())
    gold = {
        d["id"]: d["annotation_sets"][0]["annotations"] for d in reference["documents"]
    }
    for arm in ("dense", "graph"):
        outcomes = Counter()
        deltas = {}
        for key, b in right.items():
            doc, hyp, a = key
            if a != arm:
                continue
            x = left[key]
            require(
                x["ids"] == b["ids"] and x["context"] == b["context"],
                "Different input passages",
            )
            expected = gold[doc][hyp]["choice"]
            delta = int(b["label"] == expected) - int(x["label"] == expected)
            outcomes[delta] += 1
            deltas.setdefault(doc, []).append(delta)
        diffs = np.array([np.mean(d) for d in deltas.values()])
        sample = (
            np.random.default_rng(42).choice(diffs, (5000, len(diffs))).mean(axis=1)
        )
        print(
            arm,
            "reader vs original",
            outcomes[1],
            "wins",
            outcomes[-1],
            "losses",
            outcomes[0],
            "ties",
            round(np.mean(diffs) * 100, 3),
            "pp, agreement bootstrap 95%",
            np.percentile(sample * 100, [2.5, 97.5]),
        )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("reference", type=Path)
    p.add_argument("challenger", type=Path, nargs="?")
    args = p.parse_args()
    if args.challenger:
        compare(args.reference, args.challenger)
    else:
        audit(args.reference)
