from types import SimpleNamespace
import asyncio, copy, json
import pytest
from graph import ClauseExtractor, units, edges
from engine import Index, validate
from benchmark.corpus import strip
from benchmark.report import hits, stats

RULE = "§2. The Recipient must erase all copies, subject to §9."
EXCEPTION = "§9. The Recipient may retain one archival copy for audit."
TEXT = RULE + "\r\n§5. Product evaluation is permitted.\n" + EXCEPTION


def extract(text):
    p = ClauseExtractor()
    r = asyncio.run(p.extract(SimpleNamespace(text=text)))
    return r.relations, p.warnings


def test_source():
    text = "📄\r\n" + TEXT + "\n1. Limits\nThe duty survives."
    us = units(text)
    assert all(text[u.start : u.end] == u.text for u in us)
    assert "".join(u.text for u in us).replace("\n", "") == text.replace(
        "\n", ""
    ).replace("\r", "")
    assert us[-1].section == "1"
    assert "Limits" in us[-1].text


def test_exception():
    links, warnings = extract(TEXT)
    assert not warnings
    assert {l.type for l in links} == {"REFERENCES", "EXCEPTION_TO"}
    ex = next(l for l in links if l.type == "EXCEPTION_TO")
    assert ex.from_entity == "clause:c2" and ex.to_entity == "clause:c0"
    assert TEXT[ex.properties["start"] : ex.properties["end"]] == "may retain"


def test_party_and_missing():
    assert not extract(TEXT.replace("Recipient may", "Discloser may"))[0]
    assert extract(TEXT.replace("Recipient may", "Discloser may"))[1]
    assert "Unresolved" in extract(RULE)[1][0]


def test_qualifications():
    links, _ = extract(
        "“Records” means files.\nThe Recipient shall:\na) protect Records;\nb) limit access."
    )
    assert sorted(l.type for l in links) == ["ITEM_OF", "ITEM_OF", "USES_DEFINITION"]


def test_verifier():
    u = units(TEXT)[0]

    def check(raw):
        return validate(raw, {"c0": u}, TEXT, "Recipient must act")

    assert check("bad")["error"] == "malformed"
    assert check('{"label":"NotMentioned","cite":[]}') == dict(
        label="NotMentioned", cite=[]
    )
    assert (
        check('{"label":"Entailment","cite":["c8"]}')["error"] == "unsupported citation"
    )
    assert check('{"label":"Entailment","cite":[]}')["error"] == "missing citation"
    assert (
        validate('{"label":"Entailment","cite":["c0"]}', {"c0": u}, "x", "test")[
            "error"
        ]
        == "source mismatch"
    )


def test_bad_provenance(monkeypatch):
    async def fake(*args, **kwargs):
        return [
            dict(
                src="clause:c2",
                dst="clause:c0",
                kind="EXCEPTION_TO",
                doc=json.dumps(
                    {"properties_json": json.dumps({"start": 0, "end": 999})}
                ),
            )
        ]

    monkeypatch.setattr("graph.query", fake)
    with pytest.raises(ValueError):
        asyncio.run(edges("ns", units(TEXT), ["c0"]))


def test_scoring():
    assert stats([[1, 0, 0, 1], [0, 1, 0, 0], [0, 0, 1, 0]])["accuracy"] == 0.75
    assert hits({"spans": [[0, len(RULE)]]}, [0], {"c0": units(TEXT)[0]}, ["c0"]) == {0}


def test_no_gold_access(monkeypatch):
    raw = dict(
        labels={"foo": {"hypothesis": "The Recipient must erase all copies."}},
        documents=[
            dict(
                id=1,
                text=TEXT,
                annotation_sets=[
                    {"annotations": {"foo": {"choice": "Contradiction", "spans": [0]}}}
                ],
            )
        ],
    )
    changed = copy.deepcopy(raw)
    changed["documents"][0]["annotation_sets"] = [
        {"annotations": {"foo": {"choice": "Entailment", "spans": [9]}}}
    ]
    assert strip(raw) == strip(changed)

    async def run(data):
        docs, claims = strip(data)
        idx = Index(docs[0][1], "dummy")
        rank, _ = idx.rank(claims["foo"])
        trace = await idx.retrieve(rank, mode="dense")
        assert trace == await idx.retrieve(rank, mode="disabled")
        return trace, validate(
            '{"label":"Entailment","cite":["c0"]}', idx.by, idx.text, claims["foo"]
        )

    assert asyncio.run(run(raw)) == asyncio.run(run(changed))
