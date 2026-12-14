"""Offline development evidence diagnostics. No model inference."""

import json
import sys
from pathlib import Path

from ..reader_audit import require
from ..report import hits
from ..run import lines
from ..scope.impact import paired
from .governing import POLICIES, expand
from .inputs import ARMS, PROBE, passages
from .score import save


def collect():
    gold = {
        d["id"]: d
        for d in json.loads(Path("data/contract-nli/dev.json").read_text())["documents"]
    }
    data = []
    for (d, k, _, by, arms), r in zip(passages("compare"), lines(PROBE), strict=True):
        if r["sizes"]:
            sizes = r["sizes"]
        ids = arms["dense"]
        for policy in POLICIES:
            chosen, paths = expand(ids, sizes, r["links"], policy)
            require(expand(ids, sizes, [], policy) == (ids, []), "Disabled drift")
            require(
                set(chosen) - set(ids) == {t for _, _, t in paths}
                and all(o in chosen for o, _, _ in paths),
                "Unlinked addition",
            )
            arms[policy] = chosen
        spans = gold[d]["annotation_sets"][0]["annotations"][k]["spans"]
        data.append(
            (
                d,
                k,
                len(spans),
                {a: hits(gold[d], spans, by, v) for a, v in arms.items()},
            )
        )
    require(len(data) == 850, "Wrong group size")
    return data


def summary(data, arm):
    full = {}
    recall = {}
    count = complete = missed = gained = lost = better = worse = 0
    total = 0
    changes = []
    for d, k, n, sets in data:
        if n == 0:
            continue
        old, new = sets["dense"], sets[arm]
        count += 1
        complete += len(new) == n
        missed += not new
        total += len(new) / n
        gained += len(new - old)
        lost += len(old - new)
        better += len(new) > len(old)
        worse += len(new) < len(old)
        if old != new:
            changes.append([d, k, sorted(new - old), sorted(old - new)])
        full.setdefault(d, []).append(int(len(new) == n) - int(len(old) == n))
        recall.setdefault(d, []).append((len(new) - len(old)) / n)
    return {
        "eligible": count,
        "complete": complete,
        "missed": missed,
        "recall": total / count,
        "better": better,
        "worse": worse,
        "gained": gained,
        "lost": lost,
        "recall_vs_dense": paired(list(recall.values())),
        "complete_vs_dense": paired(list(full.values())),
        "changes": changes,
    }


def report():
    data = collect()
    first = data[: 20 * 17]
    calibration = {a: summary(first, a) for a in (*ARMS, *POLICIES)}
    choice = max(
        POLICIES, key=lambda a: (calibration[a]["complete"], calibration[a]["recall"])
    )
    return {
        "first20": calibration,
        "choice": choice,
        **{
            k: {a: summary(group, a) for a in (*ARMS, choice)}
            for k, group in [("next30", data[len(first) :]), ("all50", data)]
        },
    }


if __name__ == "__main__":
    result = report()
    save(Path(sys.argv[2]), result, sys.argv[1] == "check")
    for group in ("first20", "next30", "all50"):
        for a, r in result[group].items():
            print(
                group,
                a,
                r["eligible"],
                r["complete"],
                r["missed"],
                round(100 * r["recall"], 2),
                r["better"],
                r["worse"],
            )
