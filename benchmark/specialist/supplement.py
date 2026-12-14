"""Paired development replay for the post hoc list supplement."""

import json
import sys
from pathlib import Path

from ..reader_audit import require
from ..report import hits
from ..run import lines
from .evidence import summary
from .governing import supplement
from .inputs import PROBE, passages
from .score import save


def report():
    gold = {
        d["id"]: d
        for d in json.loads(Path("data/contract-nli/dev.json").read_text())["documents"]
    }
    data = []
    traces = []
    for (d, k, _, by, arms), r in zip(passages("compare"), lines(PROBE), strict=True):
        if r["sizes"]:
            sizes = r["sizes"]
        dense, narrow = arms["dense"], arms["narrow"]
        ids, paths = supplement(dense, narrow, sizes, r["links"])
        require(
            set(narrow) - set(dense) <= set(ids)
            and set(ids) - set(narrow) == {b for a, b in paths}
            and all(a in ids for a, b in paths),
            "Lost link endpoint",
        )
        require(supplement(dense, dense, sizes, []) == (dense, []), "Disabled mismatch")
        if paths:
            traces.append(
                {
                    "doc": d,
                    "key": k,
                    "added": paths,
                    "displaced": sorted(set(narrow) - set(ids)),
                }
            )
        spans = gold[d]["annotation_sets"][0]["annotations"][k]["spans"]
        data.append(
            (
                d,
                k,
                len(spans),
                {
                    a: hits(gold[d], spans, by, v)
                    for a, v in {
                        "dense": dense,
                        "narrow": narrow,
                        "supplement": ids,
                    }.items()
                },
            )
        )
    require(len(data) == 850, "Incomplete comparison")
    vs_narrow = [(d, k, n, {**sets, "dense": sets["narrow"]}) for d, k, n, sets in data]
    contrast = summary(vs_narrow, "supplement")
    return {
        "traces": traces,
        "against_dense": summary(data, "supplement"),
        "against_narrow": {
            k.replace("_vs_dense", "_vs_narrow"): v for k, v in contrast.items()
        },
    }


if __name__ == "__main__":
    result = report()
    save(Path(sys.argv[2]), result, sys.argv[1] == "check")
    print(len(result["traces"]), "changed inputs")
    for arm in ("against_dense", "against_narrow"):
        print(arm, {k: v for k, v in result[arm].items() if k != "changes"})
