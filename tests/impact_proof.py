"""Live HydraDB integration probe using one fictional agreement and a link removal control."""

import asyncio
import re

from cases import SAMPLES
from impact import trace


def without_records(text):
    return re.sub(r"\n\nSection 6\. Records\n[^\n]+", "", text)


def describe(report):
    original = report["original"]
    return {
        hit["number"]: [
            (edge["source"], edge["kind"], edge["target"])
            for index in hit["path"]
            for edge in [original["links"][index]]
        ]
        for hit in original["affected"]
    }


async def main():
    original = SAMPLES[0]["text"]
    removal = without_records(original)
    report = await trace(original, removal)
    paths = describe(report)
    assert report["removed"] == ["6"] and not report["edited"]
    assert len(report["original"]["links"]) == 5
    assert len(report["draft"]["links"]) == 1
    assert paths == {
        "2": [("2", "REFERENCES", "6")],
        "7": [("7", "SURVIVES", "6")],
        "3": [("7", "SURVIVES", "6"), ("7", "SURVIVES", "3")],
    }
    issues = report["draft"]["issues"]
    assert [i["section"] for i in issues] == ["2", "7"]
    assert all(removal[i["start"] : i["end"]] == "Section 6" for i in issues)
    print("Remove Section 6 • missing references in Section 2 and Section 7")
    for n, path in paths.items():
        print(
            f"Review Section {n}",
            " + ".join(f"Section {s} {k} Section {t}" for s, k, t in path),
        )
    # Control changes the text in both inputs, keeping the exact same deletion.
    control = original.replace(
        "obligations in Section 3 continue", "obligations continue"
    )
    ablated = await trace(control, without_records(control))
    assert [i["section"] for i in ablated["draft"]["issues"]] == ["2", "7"]
    assert describe(ablated) == {k: v for k, v in paths.items() if k != "3"}
    print(
        "Remove the Section 7 → Section 3 reference from both inputs • Section 3 drops out, Section 2 and Section 7 remain"
    )
    revision = removal.replace(", subject to Section 6", "").replace(
        "for any copy kept under Section 6 ", ""
    )
    checked = await trace(original, revision)
    assert checked["edited"] == ["2", "7"] and not checked["draft"]["issues"]
    assert checked["original"]["version"] == report["original"]["version"]
    assert checked["draft"]["version"] != report["draft"]["version"]
    assert [h["number"] for h in checked["draft"]["affected"]] == ["3"]
    print(
        "Edit Section 2 and Section 7 • zero detected missing references, review Section 3"
    )
    print("Fictional integration check only. No model or benchmark used.")


if __name__ == "__main__":
    asyncio.run(main())
