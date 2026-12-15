"""Descriptive breakdowns for the ClauseTrace article, using existing test records."""

import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "benchmark" / "results" / "test"


def count():
    manifest = json.loads((ROOT / "manifest.json").read_bytes())
    changes = json.loads((ROOT / "changes.json").read_bytes())
    paired = json.loads((ROOT / "summary.json").read_bytes())["paired"]
    # The scorer omits pairs with identical correctness and evidence coverage.
    margins = {doc: 0 for doc in manifest["docs"]}
    claims = {key: Counter() for key in manifest["keys"]}
    seen = set()
    for row in changes:
        doc, key, delta = row["doc"], row["key"], row["delta"]
        if (doc, key) in seen or delta not in (-1, 0, 1):
            raise ValueError("Invalid change record")
        seen.add((doc, key))
        margins[doc] += delta
        claims[key][delta] += 1
    wins = sum(c[1] for c in claims.values())
    losses = sum(c[-1] for c in claims.values())
    if (wins, losses) != (paired["wins"], paired["losses"]):
        raise ValueError("Change records disagree with the paired test summary")
    return Counter(margins.values()), claims


if __name__ == "__main__":
    histogram, by_claim = count()
    print("Net correct answers per NDA, number of NDAs")
    for margin, n in sorted(histogram.items()):
        print(f"{margin:+d}, {n}")
    print("Claim, wins, losses, net")
    for name, row in by_claim.items():
        print(f"{name}, {row[1]}, {row[-1]}, {row[1] - row[-1]:+d}")
