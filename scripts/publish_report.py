"""Build the public evaluation view from audited aggregates only."""

from pathlib import Path
import json, hashlib

root = Path("benchmark/results/test")


def build():
    summary = json.loads((root / "summary.json").read_text())
    counts = json.loads((root / "diagnostics.json").read_text())["counts"]
    assert (
        summary["complete"] and summary["graph"]["n"] == summary["dense"]["n"] == 2091
    )
    assert (
        hashlib.sha256((root / "predictions.jsonl").read_bytes()).hexdigest()
        == "c2455ed435e4d4f644f2a2eccae077efefc4122756600e2c1502f469b6b23c4f"
    )
    result = {"scores": summary, "counts": counts}
    Path("static/evaluation.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    build()
