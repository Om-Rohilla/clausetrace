"""Continue a stopped neutral study at the first unrecorded call only."""

import argparse
import asyncio
import json
from pathlib import Path

import challenger
import graph
from review_reader import QWEN_DIGEST, check_revision

from ..corpus import HASH
from ..reader_audit import require
from ..run import append, lines, sha
from .recheck import SYSTEM, inputs, verify


def prefix(selected, completed):
    require(0 < len(completed) < len(selected), "Expected an incomplete ledger")
    for original, saved in zip(selected, completed):
        require(
            original["run"] == saved["parent"]
            and all(original[k] == saved[k] for k in ("doc", "key", "arm", "ids"))
            and saved["attempts"] == 1,
            "Different or missing prior decision",
        )
    return selected[len(completed) :]


async def resume(root):
    require(
        root.parent == Path("runs") and root.name.startswith("neutral-"),
        "Local runs only",
    )
    m = json.loads((root / "manifest.json").read_text())
    docs, claims, _, _, selected = inputs(m["stage"])
    require(
        m["split"] == "dev"
        and m["corpus"] == HASH["dev"]
        and m["digest"] == QWEN_DIGEST
        and m["model"] == challenger.MODELS["qwen"]
        and m["docs"] == [d for d, _ in docs]
        and m["options"] == challenger.OPTIONS
        and m["system"] == graph.digest(SYSTEM)
        and m["checks"] == len(selected),
        "Protocol changed",
    )
    for name, h in m["files"].items():
        require(sha(name) == h, "Changed source " + name)
    ledger = root / "rechecks.jsonl"
    remaining = prefix(selected, lines(ledger))
    print("Prefix SHA", sha(ledger), "remaining", len(remaining), flush=True)
    await check_revision()
    texts = dict(docs)
    for row in remaining:
        d, k = row["doc"], row["key"]
        passages = {u.id: u for u in graph.units(texts[d]) if u.id in row["ids"]}
        require(
            set(passages) == set(row["ids"])
            and row["version"] == graph.digest(texts[d]),
            "Source mismatch",
        )
        result = await verify(claims[k], texts[d], passages)
        append(
            ledger,
            dict(
                parent=row["run"],
                doc=d,
                key=k,
                arm=row["arm"],
                ids=row["ids"],
                **result,
            ),
        )
    await check_revision()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    asyncio.run(resume(parser.parse_args().root))
