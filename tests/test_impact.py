import re

import pytest
from fastapi.testclient import TestClient

import app
import impact
from cases import SAMPLES

SOURCE = SAMPLES[0]["text"]
DRAFT = re.sub(r"\n\nSection 6\. Records\n[^\n]+", "", SOURCE)
DATA = {"before": SOURCE, "after": DRAFT}


def test_broken_unicode():
    text = "📄\r\n" + DRAFT
    _, groups = impact.split(text)
    issues = impact.unresolved(groups)
    assert [i["section"] for i in issues] == ["2", "7"]
    assert all(text[i["start"] : i["end"]] == "Section 6" for i in issues)
    assert not impact.unresolved(impact.split(SOURCE)[1])
    for bad in (
        "Just a sentence without any section numbers.",
        SOURCE + "\nSection 2. Duplicate heading.",
    ):
        with pytest.raises(impact.Unsupported):
            impact.split(bad)


def test_paths():
    snap = {
        "links": [
            {"source": a, "target": b}
            for a, b in [("2", "6"), ("6", "2"), ("7", "6"), ("7", "3"), ("4", "5")]
        ]
    }
    assert impact.paths(snap, ["6"]) == [
        {"number": "2", "path": [0]},
        {"number": "7", "path": [2]},
        {"number": "3", "path": [2, 3]},
    ]


def test_validation():
    c = TestClient(app.app)
    for bad in [
        {**DATA, "before": "x"},
        {**DATA, "after": DRAFT + "\u202a"},
        {**DATA, "ns": "spoof"},
        {**DATA, "before": "a" * 12001},
    ]:
        assert c.post("/api/impact", json=bad).status_code == 422
    assert (
        c.post(
            "/api/impact", json=DATA, headers={"origin": "https://elsewhere.invalid"}
        ).status_code
        == 403
    )


@pytest.mark.parametrize("broken", ["ingest", "read", "missing", "cleanup", None])
def test_database_required(monkeypatch, broken):
    used = []
    cleaned = []

    async def put(text, ns):
        used.append(ns)
        if broken == "ingest":
            raise ConnectionError
        return int(broken == "missing"), []

    async def get(ns, us, ids):
        if broken == "read":
            raise ConnectionError
        return []

    async def delete(statement, ns):
        cleaned.append(ns)
        if broken == "cleanup":
            raise ConnectionError

    monkeypatch.setattr(impact.graph, "ingest", put)
    monkeypatch.setattr(impact.graph, "edges", get)
    monkeypatch.setattr(impact.graph, "query", delete)
    r = TestClient(app.app).post("/api/impact", json=DATA)
    assert used == cleaned and len(set(used)) == len(used)
    if broken:
        assert r.status_code == 503 and "affected" not in r.text
    else:
        assert len(used) == 2 and r.status_code == 200
        assert r.json()["removed"] == ["6"]
        assert r.json()["original"]["affected"] == []


def test_sample_recording_matches_source():
    import hashlib
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    saved = json.loads((root / "static/example.json").read_bytes())
    assert all("\u00a7" not in sample["text"] for sample in SAMPLES)
    assert saved["version"] == hashlib.sha256(SOURCE.encode()).hexdigest()
    for unit in saved["units"]:
        assert SOURCE[unit["start"] : unit["end"]] == unit["text"]
    export = (root / "docs/example.md").read_text()
    assert saved["version"] in export and saved["run"] in export
    for name in ("example.md", "revision.md", "impact.md", "why-section-three.md"):
        assert "\u00a7" not in (root / "docs" / name).read_text()
