import asyncio
import json
from types import SimpleNamespace

import pytest

import graph
from benchmark.corpus import strip
from scope_graph import ScopeExtractor, ScopeIndex, fetch

TEXT = """2.1 Restrictions do not cover the following:
2.1.1 materials lawfully obtained from others.
2.1.2 work independently created.
2.2 Each party shall use the materials only
for the evaluation.
2.3 Refer to clause 2.1 for exclusions."""


def extract(text):
    result = asyncio.run(ScopeExtractor().extract(SimpleNamespace(text=text)))
    return {
        (r.from_entity, r.type, r.to_entity): text[
            r.properties["start"] : r.properties["end"]
        ].strip()
        for r in result.relations
    }


def test_new_scope_edges_and_boundaries():
    paths = extract(TEXT)
    assert paths["clause:c1", "ITEM_OF", "clause:c0"] == "2.1.1"
    assert paths["clause:c2", "ITEM_OF", "clause:c0"] == "2.1.2"
    assert paths["clause:c4", "CONTINUES", "clause:c3"] == "for"
    assert paths["clause:c5", "REFERENCES", "clause:c0"] == "clause 2.1"
    assert ("clause:c3", "ITEM_OF", "clause:c0") not in paths
    assert not extract("1. Recipient shall act.\n2. Discloser must follow clause 1.")


def test_no_label_input():
    def input_with(value):
        doc = {"id": 42, "text": TEXT, "annotation_sets": [{"annotations": value}]}
        return strip(
            {
                "documents": [doc],
                "labels": {"a": {"hypothesis": "Restrictions apply.", "gold": value}},
            }
        )

    left, right = input_with("supported"), input_with("scrambled")
    assert left == right and extract(left[0][0][1]) == extract(right[0][0][1])


def test_preserve_anchors_and_real_budget():
    idx = object.__new__(ScopeIndex)
    idx.sizes = {f"c{i}": 100 for i in range(8)}
    ranked = list(idx.sizes)
    seeds = idx.pack(ranked, 12)
    links = [
        dict(src="c0", dst="c7", kind="ITEM_OF"),
        dict(src="c6", dst="c2", kind="ITEM_OF"),
    ]
    result = idx.expand(ranked, seeds, links, 12, "broad")
    assert result["ids"][:2] == ranked[:2] and result["added"] == ["c7"]
    assert result["context"] == 600 and result["displaced"] == ["c5"]
    assert result["paths"] == links[:1]
    idx.sizes["c7"] = 509
    assert idx.expand(ranked, seeds, links, 12, "broad")["ids"] == seeds


def test_provenance_rejects_invalid_ranges(monkeypatch):
    async def bad(*args, **kwargs):
        return [
            dict(
                src="clause:c0",
                dst="clause:c1",
                kind="CONTINUES",
                doc=json.dumps(
                    {
                        "properties_json": json.dumps(
                            {"start": 0, "end": 99999, "method": "clause-scope-2"}
                        )
                    }
                ),
            )
        ]

    monkeypatch.setattr(graph, "query", bad)
    with pytest.raises(ValueError, match="Invalid structural link"):
        asyncio.run(fetch("scope", {u.id: u for u in graph.units(TEXT)}, ["c0"]))
