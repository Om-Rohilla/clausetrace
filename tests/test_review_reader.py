import asyncio
from types import SimpleNamespace

import httpx
import pytest
from fastapi import HTTPException
from pydantic import ValidationError

import review_reader as reader
from app import Review


@pytest.mark.parametrize("n, wide, k", [(8, False, 3), (8, True, 12), (13, False, 12)])
def test_limits(monkeypatch, n, wide, k):
    monkeypatch.setattr(reader, "READER", "original")

    async def answer(claim, arm, budget):
        assert arm == "graph" and budget == k
        return {"label": "NotMentioned"}

    idx = SimpleNamespace(us=range(n), answer=answer)
    result = asyncio.run(reader.answer(idx, "The buyer has a duty.", wide))
    assert result["model"] == "qwen2.5:3b" and result["passage_limit"] == k


def test_wrong_revision_stops_before_generation(monkeypatch):
    monkeypatch.setattr(reader, "READER", "qwen")

    async def tags(client, url):
        assert url == "http://127.0.0.1:11434/api/tags"
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json={"models": [{"name": "qwen3.5:9b", "digest": "changed"}]},
        )

    monkeypatch.setattr(httpx.AsyncClient, "get", tags)
    with pytest.raises(HTTPException) as raised:
        asyncio.run(
            reader.answer(SimpleNamespace(us=[]), "The buyer has a duty.", False)
        )
    assert raised.value.status_code == 503


@pytest.mark.parametrize("arg", [{"expanded": "yes"}, {"model": "remote"}, {"k": 40}])
def test_client_cannot_select_a_model_or_custom_budget(arg):
    with pytest.raises(ValidationError):
        Review(text="The buyer must pay on time.", claim="The buyer must pay.", **arg)


def test_9b_serializes_generation(monkeypatch):
    monkeypatch.setattr(reader, "READER", "qwen")
    monkeypatch.setattr(reader, "generation", asyncio.Lock())
    calls = []

    async def checked():
        calls.append("verified")

    async def fake(idx, claim, name, k):
        assert name == "qwen" and k == 12
        calls.append("start")
        await asyncio.sleep(0)
        calls.append("finish")
        return {"error": None}

    async def submit():
        return await asyncio.gather(
            *(
                reader.answer(SimpleNamespace(us=[]), "Public claim.", True)
                for _ in range(2)
            )
        )

    monkeypatch.setattr(reader, "check_revision", checked)
    monkeypatch.setattr(reader.challenger, "read", fake)
    assert all(r["model"] == "qwen3.5:9b" for r in asyncio.run(submit()))
    assert calls == ["verified", "start", "finish"] * 2
