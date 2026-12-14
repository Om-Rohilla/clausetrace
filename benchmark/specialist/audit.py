"""Validate source inputs and trace changed decisions to evidence differences."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from ..reader_audit import require
from ..run import lines, sha
from .inputs import ARMS, BASE, PROBE, TOK, prepare
from .score import evaluate, read, save
from .sensitivity import prepare as synthetic

ROOT = Path("benchmark/specialist/records")


def fingerprints():
    files = [
        PROBE,
        BASE / "coverage/retrieval.jsonl",
        BASE / "qwen-pilot/predictions.jsonl",
        BASE / "qwen-confirmation/predictions.jsonl",
    ]
    files.extend(
        Path(f)
        for f in [
            "graph.py",
            "engine.py",
            "scope_graph.py",
            "benchmark/corpus.py",
            "benchmark/report.py",
            "requirements-specialist.txt",
        ]
    )
    files.extend(sorted(ROOT.parent.glob("*.py")))
    files.extend(p for p in sorted(ROOT.rglob("*.json*")) if p.name != "checksums.json")
    return {str(f): sha(f) for f in files}


def rebuild(choice):
    with TemporaryDirectory() as folder:
        for stage in ("pilot", "safety", "compare"):
            target = Path(folder) / stage
            if stage == "safety":
                synthetic(target)
            else:
                prepare(
                    stage,
                    target,
                    ["single", "packed"] if stage == "pilot" else [choice["style"]],
                )
                require(
                    sha(target / "layout.json") == sha(ROOT / stage / "layout.json"),
                    "Token lengths changed",
                )
            for f in (ROOT / stage).glob("*.jsonl"):
                require(
                    lines(f)[0]["jobs"] == sha(target / "jobs.json"),
                    "Token inputs changed",
                )


def changes(choice):
    require(choice["model"] == "weighted", "Unexpected published choice")
    rows, p, _ = read(ROOT / "compare", "compare", [choice["style"]], [choice["model"]])
    results = {}
    for a in ARMS:
        results[a] = evaluate(rows, p, a, **choice)[1]
    inputs = {(d, k, a): (tags, ev) for d, k, a, _, tags, _, ev, _ in rows}
    audit = {}
    for a in ARMS[1:]:
        changed = improved = fixed = broken = same = 0
        details = []
        for (d, k), base in results["dense"].items():
            new = results[a][d, k]
            old_ids, old_recall = inputs[d, k, "dense"]
            new_ids, new_recall = inputs[d, k, a]
            require(
                old_ids != new_ids or base == new,
                "Same windows gave different decisions",
            )
            changed += old_ids != new_ids
            if old_recall is not None and new_recall > old_recall:
                improved += 1
                fixed += new[1] > base[1]
                broken += new[1] < base[1]
                same += new[0] == base[0]
            if new[0] != base[0]:
                details.append(
                    {
                        "doc": d,
                        "key": k,
                        "dense": base[0],
                        "other": new[0],
                        "delta": new[1] - base[1],
                        "dense_recall": old_recall,
                        "other_recall": new_recall,
                    }
                )
        audit[a] = {
            "changed_inputs": changed,
            "better_recall": improved,
            "fixed_given_better": fixed,
            "broken_given_better": broken,
            "unchanged_label_given_better": same,
            "changes": details,
        }
    return audit


if __name__ == "__main__":
    mode = sys.argv[1]
    require(mode in ("check", "write"), "Unknown mode")
    choice = json.loads((ROOT / "choice.json").read_text())
    if TOK.exists():
        rebuild(choice)
    else:
        print(
            "Auditing saved window lengths and IDs. Install pinned tokenizer to reconstruct input tokens."
        )
    audit = changes(choice)
    for a, r in audit.items():
        print(a, {k: v for k, v in r.items() if k != "changes"})
    save(ROOT / "changes.json", audit, mode == "check")
    save(ROOT / "checksums.json", fingerprints(), mode == "check")
