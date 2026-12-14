import asyncio
import json

import pytest

import engine
from benchmark.scope import recheck
from benchmark.scope.context import pairs, rerank
from graph import units


def test_joint_scoring_uses_only_crossing_pairs():
    row = {
        "seeds": ["c0", "c2"],
        "order": ["c0", "c2", "c1", "c3"],
        "links": [
            {"src": "c1", "dst": "c2"},
            {"src": "c2", "dst": "c0"},
            {"src": "c1", "dst": "c3"},
        ],
    }
    assert pairs(row, "linked") == [("c2", "c1")]
    assert pairs(row, "adjacent") == [("c0", "c1"), ("c2", "c1"), ("c2", "c3")]
    idx = object.__new__(engine.Index)
    idx.sizes = {i: 160 for i in row["order"]}
    assert rerank(idx, row["seeds"], [(0.8, "c2", "c1")]) == ["c0", "c2", "c1"]
    idx.sizes["c1"] = 500
    assert rerank(idx, row["seeds"], [(0.8, "c2", "c1")]) == row["seeds"]


@pytest.mark.parametrize("ref,error", [("c0", None), ("c20", "unsupported citation")])
def test_second_pass_validates_citations(monkeypatch, ref, error):
    source = "The vendor must pay storage fees."
    claim = "The vendor must pay fees for storage."

    class Reply:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "message": {
                    "content": json.dumps({"label": "Entailment", "cite": [ref]})
                },
                "prompt_eval_count": 20,
                "eval_count": 10,
            }

    async def post(_, url, json):
        assert url == "http://127.0.0.1:11434/api/chat"
        assert json["messages"][0]["content"] == recheck.SYSTEM
        assert "[c0] " + source in json["messages"][1]["content"]
        return Reply()

    monkeypatch.setattr(recheck.httpx.AsyncClient, "post", post)
    result = asyncio.run(recheck.verify(claim, source, {"c0": units(source)[0]}))
    assert result["error"] == error
    assert bool(result["label"]) == (error is None)
