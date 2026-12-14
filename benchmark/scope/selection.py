"""Offline development selection. No inference or database required."""

import json
import sys
from pathlib import Path

import engine
from graph import units
from scope_graph import ScopeIndex
from ..corpus import HASH, load
from ..reader_audit import require
from ..report import hits, stats
from ..run import lines, sha


def check_files(root):
    m = json.loads((root / "manifest.json").read_text())
    require(m["split"] == "dev" and m["corpus"] == HASH["dev"], "Unexpected split")
    for name, fingerprint in m["files"].items():
        if name.startswith("models/") and not Path(name).exists():
            continue
        require(sha(name) == fingerprint, "Source changed " + name)
    return m


def pilot(root, docs, claims, gold):
    m = check_files(root)
    require(
        m["docs"] == [i for i, _ in docs] and m["keys"] == list(claims),
        "Pilot group changed",
    )
    base = Path("benchmark/readers/qwen-pilot")
    rows = lines(root / "predictions.jsonl")
    reference = {
        (r["doc"], r["key"]): r
        for r in lines(base / "predictions.jsonl")
        if r["arm"] == "dense"
    }
    require(len(rows) == len(reference) == 51, "Missing pilot rows")
    cm = [[0] * 4 for _ in engine.LABELS]
    source = dict(docs)
    for r in rows:
        i, key = r["doc"], r["key"]
        old = reference.pop((i, key))
        require(
            r["ids"] == r["seeds"] == old["ids"]
            and r["arm"] == "dense"
            and r["attempts"] == 1
            and r["context"] == old["context"],
            "Different pilot inputs",
        )
        if not r["error"]:
            by = {u.id: u for u in units(source[i]) if u.id in r["ids"]}
            require(
                engine.validate(r["raw"], by, source[i], claims[key])
                == dict(label=r["label"], cite=r["cite"]),
                "Invalid pilot result",
            )
        else:
            require(not r["label"] and not r["cite"], "Invalid rejection")
        actual = gold[i]["annotation_sets"][0]["annotations"][key]["choice"]
        cm[engine.LABELS.index(actual)][
            engine.LABELS.index(r["label"]) if r["label"] else 3
        ] += 1
    scores = stats(cm)
    baseline = json.loads((base / "summary.json").read_text())["dense"]
    new = (
        scores["accuracy"] > baseline["accuracy"]
        and scores["macro_f1"] >= baseline["macro_f1"]
    )
    return dict(**scores, selected="alternate" if new else "current")


def retrieval(root, docs, claims, gold):
    m = check_files(root)
    require(
        m["docs"] == [i for i, _ in docs] and m["keys"] == list(claims),
        "Probe group changed",
    )
    records = lines(root / "retrieval.jsonl")
    source = Path("benchmark/readers/coverage/retrieval.jsonl")
    ref = {
        (r["doc"], r["claim"], r["arm"]): r["ids"]
        for r in lines(source)
        if r["k"] == engine.K
    }
    require(len(records) == len(docs) * len(claims) == 850, "Missing rows")
    modes = ["dense", "graph", "neighbor", "narrow", "broad"]
    counts = {
        k: dict(
            changed=0,
            complete=0,
            missed=0,
            better=0,
            worse=0,
            recovered=0,
            lost=0,
            recall=0.0,
        )
        for k in modes
    }
    n = 0
    idx = object.__new__(ScopeIndex)
    for row, (d, text, key) in zip(
        records, ((i, t, k) for i, t in docs for k in claims)
    ):
        require((row["doc"], row["key"]) == (d, key), "Incorrect order")
        if key == next(iter(claims)):
            idx.sizes = row["sizes"]
            by = {u.id: u for u in units(text)}
            require(set(idx.sizes) == by.keys(), "Missing passage sizes")
        seeds = row["seeds"]
        require(
            seeds == ref[d, key, "dense"] == idx.pack(row["order"], engine.K),
            "Dense changed",
        )
        for p in row["links"]:
            u = by[p["src"]]
            require(
                u.start <= p["start"] < p["end"] <= u.end
                and p["dst"] in by
                and {p["src"], p["dst"]}.intersection(seeds),
                "Invalid edge",
            )
        ann = gold[d]["annotation_sets"][0]["annotations"][key]["spans"]
        n += bool(ann)
        dense = hits(gold[d], ann, by, seeds)
        for name in modes:
            ids = ref[d, key, name] if name in ("dense", "graph") else row[name]
            if name in ("narrow", "broad"):
                require(
                    ids
                    == idx.expand(row["order"], seeds, row["links"], engine.K, name)[
                        "ids"
                    ],
                    "Traversal mismatch",
                )
            require(idx.pack(ids, engine.K) == ids, "Invalid context")
            c = counts[name]
            c["changed"] += int(set(ids) != set(seeds))
            if ann:
                got = hits(gold[d], ann, by, ids)
                c["complete"] += len(got) == len(ann)
                c["missed"] += not got
                c["better"] += len(got) > len(dense)
                c["worse"] += len(got) < len(dense)
                c["recovered"] += len(got - dense)
                c["lost"] += len(dense - got)
                c["recall"] += len(got) / len(ann)
    for c in counts.values():
        c["recall"] /= n
    return dict(
        n=n,
        methods=counts,
        selected=max(["graph", "narrow", "broad"], key=lambda k: counts[k]["recall"]),
    )


def score(probe, screen):
    docs, claims = load("dev")
    data = json.loads(Path("data/contract-nli/dev.json").read_text())
    gold = {d["id"]: d for d in data["documents"]}
    result = {"retrieval": retrieval(probe, docs[11:], claims, gold)}
    if screen:
        result["prompt"] = pilot(screen, docs[:3], claims, gold)
    return result


if __name__ == "__main__":
    print(
        json.dumps(
            score(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None),
            indent=2,
        )
    )
