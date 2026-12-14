"""Verify the development table independently of the official results view."""

import argparse
import json
from pathlib import Path

from .coverage_audit import audit as coverage
from .reader_audit import compare, require
from .run import lines, sha

ROOT = Path("benchmark/readers")
PUBLIC = Path("static/development.json")


def read(path):
    return json.loads(path.read_text())


def aggregate():
    rows = []
    for reader in ["original", "qwen"]:
        root = ROOT / (reader + "-confirmation")
        manifest = read(root / "manifest.json")
        scores = read(root / "summary.json")
        require(
            manifest["stage"] == "confirmation"
            and manifest["reader"] == reader
            and len(manifest["docs"]) == 8
            and scores["complete"],
            "Unexpected confirmation run",
        )
        pilot = (
            (ROOT / "qwen-pilot") if reader == "qwen" else Path("benchmark/results/dev")
        )
        require(
            read(pilot / "manifest.json")["digest"] == manifest["digest"],
            "Model changed",
        )
        data = {"model": manifest["model"], "sha256": sha(root / "predictions.jsonl")}
        for arm in ["dense", "graph"]:
            metrics = scores[arm]
            require(metrics["n"] == 136, "Incomplete confirmation")
            data[arm] = {
                key: metrics[key]
                for key in ("accuracy", "n", "macro_f1", "citation_recall", "mean_ms")
            }
        rows.append(data)
    return {"split": "dev", "agreements": 8, "readers": rows}


def smoke():
    from tests.reader_smoke import CASES

    for reader in ("original", "qwen"):
        records = lines(ROOT / ("reader-" + reader + ".jsonl"))
        require(len(records) == len(CASES), "Incomplete fixture run")
        for r, (case, _, _, expected) in zip(records, CASES):
            require(
                (r["case"], r["expected"], r["reader"]) == (case, expected, reader)
                and r["ok"] == (r["actual"] == expected and not r["error"]),
                "Fixture changed",
            )
        print(
            reader, "fictional checks", sum(r["ok"] for r in records), "/", len(records)
        )


def verify(write=False):
    for pilot in ("gemma-pilot", "qwen-pilot"):
        compare(Path("benchmark/results/dev"), ROOT / pilot)
    compare(ROOT / "original-confirmation", ROOT / "qwen-confirmation")
    coverage(ROOT / "coverage")
    smoke()
    data = aggregate()
    if write:
        PUBLIC.write_text(json.dumps(data, indent=2) + "\n")
    require(data == read(PUBLIC), "Published development table differs")
    print("Verified development records and website aggregates.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true")
    verify(parser.parse_args().publish)
