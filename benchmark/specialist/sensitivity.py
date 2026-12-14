"""An independent fictional minimal-pair safety check, outside ContractNLI."""

import json
import sys
from pathlib import Path

from tokenizers import Tokenizer

from engine import LABELS

from ..run import sha
from .inputs import TOK, TOKEN_SHA
from .score import ledger, predict, require, save

# One affirmative, one incompatible and one unrelated provision for each claim.
PAIRS = [
    (
        "The recipient may retain an archival copy.",
        "The recipient may retain an archival copy.",
        "The recipient shall not retain any archival copy.",
    ),
    (
        "The recipient must destroy every copy without exception.",
        "The recipient must destroy every copy without exception.",
        "The recipient may keep one backup as an exception to the duty to destroy every copy.",
    ),
    (
        "The recipient may share drawings with external advisers.",
        "The recipient may share drawings with external advisers.",
        "The recipient shall never share drawings with external advisers.",
    ),
    (
        "The confidentiality obligations survive termination.",
        "The confidentiality obligations survive termination.",
        "All confidentiality obligations expire immediately on termination.",
    ),
    (
        "The recipient may store files on portable drives.",
        "The recipient may store files on portable drives.",
        "The recipient is prohibited from storing files on portable drives.",
    ),
    (
        "The recipient must deliver a deletion certificate within ten days.",
        "The recipient must deliver a deletion certificate within ten days.",
        "The recipient has no obligation to provide a deletion certificate.",
    ),
]
UNRELATED = "The governing law of this agreement is the law of France."


def prepare(root):
    require(sha(TOK) == TOKEN_SHA, "Tokenizer drift")
    t = Tokenizer.from_file(str(TOK))
    t.no_padding()
    t.no_truncation()
    jobs = {}
    for i, (claim, yes, no) in enumerate(PAIRS):
        for j, premise in enumerate((yes, no, UNRELATED)):
            pair = t.encode(claim, premise)
            jobs[f"{i}/{j}"] = [pair.ids, pair.type_ids.index(1)]
    root.mkdir(parents=True, exist_ok=True)
    (root / "jobs.json").write_text(json.dumps(jobs, separators=(",", ":")))


def report(root, choice, check):
    tags = {f"{i}/{j}" for i in range(len(PAIRS)) for j in range(3)}
    names = ["weighted", "standard"] if choice["model"] == "mean" else [choice["model"]]
    tables = [ledger(root, m, tags)[0] for m in names]
    p = {
        t: [sum(col) / len(tables) for col in zip(*(table[t] for table in tables))]
        for t in tags
    }
    rows = [
        [LABELS[predict(p, [f"{i}/{j}"], choice["threshold"])] for j in range(3)]
        for i in range(len(PAIRS))
    ]
    result = {
        "correct": sum(a == b for row in rows for a, b in zip(row, LABELS)),
        "flips": sum(row[0] != row[1] for row in rows),
        "all_three": sum(row == LABELS for row in rows),
        "predictions": rows,
    }
    save(root / "sensitivity.json", result, check)
    print(result)


if __name__ == "__main__":
    mode, folder = sys.argv[1:]
    root = Path(folder)
    if mode == "prepare":
        prepare(root)
    else:
        report(
            root, json.loads((root.parent / "choice.json").read_text()), mode == "check"
        )
