"""Original fictional regression cases, never a measure of benchmark performance."""

import argparse
import asyncio
import json
import uuid

from cases import CHECKS, SAMPLES
from challenger import MODELS, read
from engine import Index
from graph import query

E, C, N = "Entailment", "Contradiction", "NotMentioned"
SOURCE = SAMPLES[0]["text"]
DELETION = CHECKS[0][1]
CASES = [
    ("Exception", SOURCE, DELETION, C),
    ("Restricted archive", SOURCE, CHECKS[1][1], E),
    ("Disclosure", SOURCE, CHECKS[2][1], C),
    ("Survival", SOURCE, CHECKS[3][1], E),
    ("Absent deadline", SOURCE, CHECKS[4][1], N),
    ("Different agreement", SAMPLES[1]["text"], DELETION, E),
    ("Explicit deadline", SAMPLES[1]["text"], CHECKS[4][1], E),
    (
        "Different party",
        SOURCE.replace("Recipient may retain", "Discloser may retain"),
        DELETION,
        "review",
    ),
    (
        "Missing section",
        "§2. The Recipient must destroy every copy, subject to §9.",
        DELETION,
        "review",
    ),
    (
        "Fresh topic",
        "The Recipient shall insure all drawings for forty days.",
        "The Recipient must insure the drawings for forty days.",
        E,
    ),
    (
        "Unrelated claim",
        "The receiving company must store each sketch in a safe.",
        "The receiving company must send a monthly invoice.",
        N,
    ),
    (
        "Explicit prohibition",
        "The Recipient shall never store the files on portable drives.",
        "The Recipient may keep these files on a portable drive.",
        C,
    ),
]


async def run(reader):
    for name, text, claim, expected in CASES:
        idx = Index(text, "fixture" + uuid.uuid4().hex)
        try:
            await idx.persist()
            result = await read(idx, claim, reader, k=3)
            actual = "review" if idx.warnings else result["label"]
            print(
                json.dumps(
                    {
                        "case": name,
                        "reader": reader,
                        "expected": expected,
                        "actual": actual,
                        "ok": actual == expected and not result["error"],
                        "error": result["error"],
                        "citations": result["cite"],
                        "ms": result["ms"],
                        "run": result["run"],
                    }
                ),
                flush=True,
            )
        finally:
            await query("MATCH (n) WHERE n.ns = $ns DETACH DELETE n", ns=idx.ns)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("reader", choices=["original", *MODELS])
    asyncio.run(run(p.parse_args().reader))
