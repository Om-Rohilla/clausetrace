"""End-to-end intervention on the scorer-only fields of one complete development NDA."""

import asyncio
import copy
import json
import uuid
from pathlib import Path

from benchmark.corpus import strip
from engine import Index, LABELS
from graph import edges


async def main():
    original = json.loads(Path("data/contract-nli/dev.json").read_text())
    original["documents"] = original["documents"][:1]
    shuffled = copy.deepcopy(original)
    annotations = shuffled["documents"][0]["annotation_sets"][0]["annotations"]
    for item in annotations.values():
        item["choice"] = LABELS[(LABELS.index(item["choice"]) + 1) % 3]
        item["spans"] = [0] if item["spans"] != [0] else [1]
    assert original != shuffled and strip(original) == strip(shuffled)
    outcomes = []
    for raw in (original, shuffled):
        docs, claims = strip(raw)
        idx = Index(docs[0][1], "leakcheck" + uuid.uuid4().hex)
        assert not await edges(idx.ns, idx.us, list(idx.by))
        await idx.persist()
        # Same actual first two hypotheses, two fresh arms, independent ingestion each time.
        checks = []
        for claim in list(claims.values())[:2]:
            for mode in ("dense", "graph"):
                result = await idx.answer(claim, mode)
                assert not result["error"], result["error"]
                checks.append(
                    {
                        k: result[k]
                        for k in ("version", "seeds", "ids", "paths", "label", "cite")
                    }
                )
        outcomes.append(checks)
    assert outcomes[0] == outcomes[1]
    print(
        "Verified 8 live calls: same seeds, selected passages, links, predictions and citations after scrambling all 17 annotations."
    )


if __name__ == "__main__":
    asyncio.run(main())
