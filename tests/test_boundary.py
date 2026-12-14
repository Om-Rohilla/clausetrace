import time
from collections import deque

import pytest
from fastapi.testclient import TestClient

import app

client = TestClient(app.app)
sample = {"text": app.SAMPLES[0]["text"], "claim": app.CHECKS[0][1]}


@pytest.mark.parametrize(
    "headers, code",
    [
        ({"origin": "https://example.invalid"}, 403),
        ({"sec-fetch-site": "same-site"}, 403),
        ({"content-type": "text/plain"}, 415),
        ({"content-encoding": "gzip"}, 415),
    ],
)
def test_boundary(headers, code):
    r = client.post("/api/review", headers=headers, json=sample)
    assert r.status_code == code
    assert r.headers["Cache-Control"] == "no-store"
    assert "frame-ancestors 'none'" in r.headers["Content-Security-Policy"]


def test_redaction_and_limits():
    for data in [
        dict(sample, text="PRIVATE" * 2000),
        dict(sample, claim="PRIVATE\u202e statement"),
        dict(sample, namespace="PRIVATE"),
    ]:
        r = client.post("/api/review", json=data)
        assert r.status_code == 422 and "PRIVATE" not in r.text
    assert (
        client.post("/api/review", json=dict(sample, text="a" * 61000)).status_code
        == 413
    )
    assert client.get("/openapi.json").status_code == 404
    assert client.get("/").headers["X-Frame-Options"] == "DENY"


def test_busy_retry(monkeypatch):
    monkeypatch.setitem(app.traffic, "testclient", deque([time.monotonic()] * 24))
    r = client.post("/api/review", json=sample)
    assert r.status_code == 429 and r.headers["Retry-After"] == "60"
