"""Check the published test comparison against Stanford labels with stdlib only."""

import hashlib
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean

RESULTS = Path("benchmark/results/test")
MANIFEST = "98ca8e42f77aad8076eb11a155cd0d2dca918f94324f5a6369eb09b29ff7ca53"
PREDICTIONS = "c2455ed435e4d4f644f2a2eccae077efefc4122756600e2c1502f469b6b23c4f"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def verified(path, digest):
    raw = path.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == digest, f"SHA-256 mismatch for {path}")
    return raw


def recount(gold, rows, summary):
    totals = {}
    for row in rows:
        pair = row["doc"], row["key"]
        check(pair in gold, f"Unknown claim {pair}")
        key = pair, row["arm"]
        check(key not in totals, f"Duplicate prediction {key}")
        totals[key] = row
    wins = {}
    n = len(gold)
    check(len(totals) == 2 * n, "Expected two predictions per claim")
    for arm in ("dense", "graph"):
        check(all((k, arm) in totals for k in gold), f"Missing {arm} prediction")
        records = {k: totals[k, arm] for k in gold}
        wins[arm] = {
            k for k, r in records.items() if not r["error"] and r["label"] == gold[k]
        }
        rejected = Counter(r["error"] for r in records.values() if r["error"])
        latency = mean(r["ms"] for r in records.values())
        metric = summary[arm]
        check(metric["n"] == n and metric["errors"] == dict(rejected), f"{arm} counts")
        check(metric["accuracy"] == len(wins[arm]) / n, f"{arm} accuracy")
        check(math.isclose(metric["mean_ms"], latency), f"{arm} latency")
        print(
            f"{arm:5}  {len(wins[arm]):,}/{n:,} correct ({len(wins[arm]) / n:.3%})"
            f"  {sum(rejected.values())} rejected  {latency:,.1f} ms mean"
        )
    up = len(wins["graph"] - wins["dense"])
    down = len(wins["dense"] - wins["graph"])
    paired = summary["paired"]
    check(
        (up, down, n - up - down) == (paired["wins"], paired["losses"], paired["ties"]),
        "Paired outcomes differ",
    )
    delta = 100 * (up - down) / n
    check(math.isclose(paired["delta_pp"], delta), "Accuracy difference")
    print(f"Graph  {up} wins, {down} losses, {n - up - down:,} ties ({delta:+.3f} pp)")


def main():
    manifest = json.loads(verified(RESULTS / "manifest.json", MANIFEST))
    source = Path("data/contract-nli/test.json")
    if not source.exists():
        raise SystemExit(
            "Review Stanford's download terms in README.md, then run make corpus."
        )
    corpus = json.loads(verified(source, manifest["corpus"]))
    gold = {
        (doc["id"], key): doc["annotation_sets"][0]["annotations"][key]["choice"]
        for doc in corpus["documents"]
        for key in corpus["labels"]
    }
    check(len(gold) == 2091, "Unexpected number of claims")
    ledger = verified(RESULTS / "predictions.jsonl", PREDICTIONS)
    summary = json.loads((RESULTS / "summary.json").read_text())
    view = json.loads(Path("static/evaluation.json").read_text())
    check(summary["complete"] and summary == view["scores"], "Stale results page")
    recount(gold, map(json.loads, ledger.splitlines()), summary)
    print("Verified published test predictions against ContractNLI. No inference ran.")


if __name__ == "__main__":
    main()
