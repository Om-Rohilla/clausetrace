"""Re-score the development retrieval probe without starting an answer model."""

import json
from pathlib import Path

from engine import CAP
from graph import units

from .corpus import HASH
from .coverage import ARMS, BUDGETS, group, score
from .reader_audit import require
from .run import lines, sha


def audit(root):
    docs, claims = group()
    manifest = json.loads((root / "manifest.json").read_text())
    require(
        manifest["corpus"] == HASH["dev"]
        and manifest["split"] == "dev"
        and manifest["docs"] == [i for i, _ in docs]
        and manifest["claims"] == list(claims)
        and manifest["answer_model"] is None
        and manifest["k"] == list(BUDGETS)
        and manifest["arms"] == list(ARMS)
        and manifest["cap"] == CAP,
        "Wrong retrieval protocol",
    )
    for name, digest in manifest["files"].items():
        if not (name.startswith("models/") and not Path(name).exists()):
            require(sha(name) == digest, "Source changed " + name)
    valid = {d: {u.id for u in units(text)} for d, text in docs}
    for row in lines(root / "retrieval.jsonl"):
        ids = set(row["ids"])
        seeds = set(row["seeds"])
        require(
            0 < len(ids) == len(row["ids"]) <= row["k"]
            and 0 < len(seeds) == len(row["seeds"]) <= row["k"]
            and (ids | seeds) <= valid[row["doc"]]
            and 0 < row["context"] <= CAP,
            "Invalid retrieval",
        )
        if row["arm"] == "dense":
            require(row["ids"] == row["seeds"] and not row["paths"], "Dense changed")
        for added in ids - seeds:
            require(
                any(
                    {path["src"], path["dst"]} == {added, seed}
                    for path in row["paths"]
                    for seed in seeds & ids
                ),
                "Unlinked addition",
            )
    summary = score(root)
    require(
        summary == json.loads((root / "summary.json").read_text()), "Score mismatch"
    )
    print(root, sha(root / "retrieval.jsonl"))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    audit(Path("benchmark/readers/coverage"))
