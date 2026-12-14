"""Descriptive agreement-level intervals for development evidence recovery."""

import json
from pathlib import Path

import numpy as np

from graph import units
from ..coverage import group
from ..reader_audit import require
from ..report import hits
from ..run import lines
from .context import PROBE


def paired(diffs):
    # Unlike the answer comparison, the number of annotated claims differs per agreement.
    totals = np.array([[sum(d), len(d)] for d in diffs], dtype=float)
    draws = np.random.default_rng(42).integers(len(diffs), size=(5000, len(diffs)))
    samples = totals[draws].sum(axis=1)
    delta = 100 * totals[:, 0].sum() / totals[:, 1].sum()
    return {
        "delta_pp": delta,
        "interval_pp": np.percentile(
            100 * samples[:, 0] / samples[:, 1], [2.5, 97.5]
        ).tolist(),
    }


def impact():
    docs, claims = group()
    data = json.loads(Path("data/contract-nli/dev.json").read_text())
    gold = {d["id"]: d for d in data["documents"]}
    records = lines(PROBE)
    require(len(records) == len(docs) * len(claims), "Incomplete probe")
    recall = []
    complete = []
    examples = {}
    for i, (d, text) in enumerate(docs):
        by = {u.id: u for u in units(text)}
        rec = []
        full = []
        for j, key in enumerate(claims):
            row = records[i * len(claims) + j]
            require((d, key) == (row["doc"], row["key"]), "Wrong group")
            spans = gold[d]["annotation_sets"][0]["annotations"][key]["spans"]
            if not spans:
                continue
            base, new = (hits(gold[d], spans, by, row[k]) for k in ("seeds", "narrow"))
            rec.append((len(new) - len(base)) / len(spans))
            full.append(int(len(new) == len(spans)) - int(len(base) == len(spans)))
            if rec[-1]:
                change = "gain" if rec[-1] > 0 else "loss"
                added = set(row["narrow"]) - set(row["seeds"])
                examples.setdefault(
                    change,
                    dict(
                        doc=d,
                        key=key,
                        seeds=row["seeds"],
                        narrow=row["narrow"],
                        paths=[
                            p
                            for p in row["links"]
                            if added.intersection([p["src"], p["dst"]])
                            and {p["src"], p["dst"]} <= set(row["narrow"])
                        ],
                        recovered=sorted(new - base),
                        lost=sorted(base - new),
                    ),
                )
        recall.append(rec)
        complete.append(full)
    return dict(
        recall=paired(recall), complete=paired(complete), first_examples=examples
    )


if __name__ == "__main__":
    print(json.dumps(impact(), indent=2))
