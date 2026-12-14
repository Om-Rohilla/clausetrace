"""Check the published artifacts without installing packages or downloading data."""

import json
import re
from itertools import product
from pathlib import Path
from urllib.parse import unquote, urlsplit

from scripts.verify_release import MANIFEST, PREDICTIONS, RESULTS, check, verified

SUMMARY = "e308fe6eb76fa3bf671499d201647d8dad2f418475d8ce9f87cc86704ba0232d"
DIAGNOSTICS = "7cca2c4382bdb43e03cf05532d5781ac28166df82416c0ca95568147a3475d22"


def check_pairs(manifest, rows):
    expected = set(product(manifest["docs"], manifest["keys"], manifest["arms"]))
    seeds = {}
    for row in rows:
        pair = row["doc"], row["key"]
        key = (*pair, row["arm"])
        check(key in expected, f"Duplicate or unexpected prediction {key}")
        expected.remove(key)
        entry = row["version"], row["seeds"]
        check(seeds.setdefault(pair, entry) == entry, f"Different inputs for {pair}")
    check(not expected, f"Missing {len(expected)} predictions")
    return len(seeds)


def check_links():
    root = Path.cwd().resolve()
    for doc in [
        Path("README.md"),
        Path("benchmark/REPORT.md"),
        *Path("docs").glob("*.md"),
    ]:
        for url in re.findall(r"\]\(([^)\s]+)\)", doc.read_text(encoding="utf-8")):
            link = urlsplit(url)
            if link.scheme or link.netloc or not link.path:
                continue
            path = (doc.parent / unquote(link.path)).resolve()
            check(root in path.parents and path.exists(), f"{doc} links to {url}")


def main():
    manifest = json.loads(verified(RESULTS / "manifest.json", MANIFEST))
    for name, digest in manifest["files"].items():
        if not name.startswith("models/"):
            verified(Path(name), digest)
    ledger = verified(RESULTS / "predictions.jsonl", PREDICTIONS)
    n = check_pairs(manifest, map(json.loads, ledger.splitlines()))
    summary = json.loads(verified(RESULTS / "summary.json", SUMMARY))
    counts = json.loads(verified(RESULTS / "diagnostics.json", DIAGNOSTICS))["counts"]
    view = json.loads(Path("static/evaluation.json").read_bytes())
    check(n == 2091 and summary["complete"], "Incomplete test run")
    check(view == {"scores": summary, "counts": counts}, "Stale evaluation page")
    check_links()
    print(
        f"Verified frozen source files, {n:,} pairs, report data and local Markdown links."
    )
    print("Run make verify with the Stanford corpus to recount correctness.")


if __name__ == "__main__":
    main()
