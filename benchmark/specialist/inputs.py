"""Prepare token pairs in the project environment without exposing any gold."""

import json
import sys
from pathlib import Path

from tokenizers import Tokenizer

from engine import CAP, K
from graph import units
from scope_graph import ScopeIndex

from ..corpus import load
from ..reader_audit import require
from ..run import lines, sha
from .model import TOKEN_SHA

BASE = Path("benchmark/readers")
PROBE = Path("benchmark/scope/records/probe/retrieval.jsonl")
TOK = Path("models/Agreemind/contractnli-legalbert-nda-weighted/tokenizer.json")

ARMS = ("dense", "graph", "neighbor", "narrow")


def passages(stage):
    docs, claims = load("dev")
    if stage == "pilot":
        saved = {}
        for name in ("qwen-pilot", "qwen-confirmation"):
            for r in lines(BASE / name / "predictions.jsonl"):
                if r["arm"] == "dense":
                    require(
                        r["ids"] == r["seeds"] and r["context"] <= CAP, "Dense drift"
                    )
                    saved[r["doc"], r["key"]] = r["ids"]
        for d, text in docs[:11]:
            by = {u.id: u for u in units(text)}
            for k, q in claims.items():
                yield d, k, q, by, {"dense": saved.pop((d, k))}
        require(not saved, "Unexpected pilot rows")
        return
    require(stage == "compare", "Development only")
    saved = {
        (r["doc"], r["claim"], r["arm"]): r["ids"]
        for r in lines(BASE / "coverage/retrieval.jsonl")
        if r["k"] == K
    }
    records = iter(lines(PROBE))
    idx = object.__new__(ScopeIndex)
    for d, text in docs[11:]:
        by = {u.id: u for u in units(text)}
        for k, q in claims.items():
            r = next(records)
            require((d, k) == (r["doc"], r["key"]), "Retrieval order changed")
            if k == next(iter(claims)):
                idx.sizes = r["sizes"]
                require(by.keys() == idx.sizes.keys(), "Unknown clause")
            arms = {a: saved.pop((d, k, a)) for a in ARMS[:2]}
            arms.update(neighbor=r["neighbor"], narrow=r["narrow"])
            require(
                arms["dense"] == r["seeds"] == idx.pack(r["order"], K), "Dense drift"
            )
            require(
                arms["narrow"]
                == idx.expand(r["order"], r["seeds"], r["links"], K, "narrow")["ids"],
                "Traversal drift",
            )
            require(
                all(idx.pack(ids, K) == ids for ids in arms.values()), "Budget exceeded"
            )
            yield d, k, q, by, arms
    require(not saved and next(records, None) is None, "Unexpected rows")


def windows(ids, sizes, question, style):
    room = 512 - question - 3
    require(room > 0 and style in ("single", "packed"), "Invalid window")
    current = []
    used = 0
    for i in sorted(ids, key=lambda s: int(s[1:])):
        for start in range(0, sizes[i], room):
            n = min(room, sizes[i] - start)
            if current and (style == "single" or used + n > room):
                yield current
                current = []
                used = 0
            current.append((i, start, n))
            used += n
    if current:
        yield current


def prepare(stage, root, styles):
    require(sha(TOK) == TOKEN_SHA, "Tokenizer drift")
    t = Tokenizer.from_file(str(TOK))
    t.no_padding()
    t.no_truncation()
    require(t.encode("A", "B").ids[::2] == [101, 102, 102], "Special tokens")
    root.mkdir(parents=True, exist_ok=True)
    jobs = {}
    layout = {}
    previous = None
    for d, k, q, by, arms in passages(stage):
        if previous != d:
            tokens = {
                i: t.encode(u.text, add_special_tokens=False).ids for i, u in by.items()
            }
            sizes = {i: len(v) for i, v in tokens.items()}
            layout[str(d)] = {"sizes": sizes, "questions": {}}
            previous = d
        query = t.encode(q, add_special_tokens=False).ids
        layout[str(d)]["questions"][k] = len(query)
        for ids in arms.values():
            for style in styles:
                for w in windows(ids, sizes, len(query), style):
                    body = [
                        x for i, start, n in w for x in tokens[i][start : start + n]
                    ]
                    ids_pair = [101, *query, 102, *body, 102]
                    jobs[tag(d, k, w)] = [ids_pair, len(query) + 2]
    (root / "layout.json").write_text(json.dumps(layout, separators=(",", ":")))
    (root / "jobs.json").write_text(json.dumps(jobs, separators=(",", ":")))
    print(stage, len(jobs), "unique windows", sha(root / "jobs.json"))


def tag(d, k, w):
    return f"{d}/{k}/" + ",".join(f"{i}.{s}.{n}" for i, s, n in w)


if __name__ == "__main__":
    stage, folder = sys.argv[1:]
    styles = (
        ["single", "packed"]
        if stage == "pilot"
        else [json.loads((Path(folder).parent / "choice.json").read_text())["style"]]
    )
    prepare(stage, Path(folder), styles)
