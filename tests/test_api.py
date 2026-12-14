import asyncio
from fastapi.testclient import TestClient
from cases import CHECKS, SAMPLES
import app
from engine import Index


def test_inputs():
    client = TestClient(app.app)
    for text in ("short", " " * 40, "abc" * 5000):
        assert (
            client.post(
                "/api/review", json=dict(text=text, claim=CHECKS[0][1])
            ).status_code
            == 422
        )
    assert (
        client.post(
            "/api/review", json={"text": SAMPLES[0]["text"], "claim": "Is this OK?"}
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/review", headers={"sec-fetch-site": "cross-site"}, json={}
        ).status_code
        == 403
    )


def test_outage(monkeypatch):
    async def fail(*a, **kw):
        raise ConnectionError

    async def cleanup(*a, **kw):
        pass

    monkeypatch.setattr(Index, "persist", fail)
    monkeypatch.setattr(app, "query", cleanup)
    r = TestClient(app.app).post(
        "/api/review", json=dict(text=SAMPLES[0]["text"], claim=CHECKS[0][1])
    )
    assert r.status_code == 503 and "Graph unavailable" in r.text


def test_namespaces(monkeypatch):
    used = []

    async def persist(idx):
        idx.warnings = []

    async def answer(idx, *a, **kw):
        used.append(idx.ns)
        return dict(label="NotMentioned", error=None, cite=[])

    cleaned = []

    async def cleanup(*a, ns):
        cleaned.append(ns)

    monkeypatch.setattr(Index, "persist", persist)
    monkeypatch.setattr(Index, "answer", answer)
    monkeypatch.setattr(app, "query", cleanup)
    for _ in range(2):
        asyncio.run(app.review(app.Review(text=SAMPLES[0]["text"], claim=CHECKS[0][1])))
    assert used == cleaned and len(set(used)) == 2
