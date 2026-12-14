"""Immutable clause spans and a document-only SelfGraph extraction plugin."""

import json
import os
import re
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from neo4j import AsyncGraphDatabase
from selfgraph import Extraction, HydraDBStore, SelfGraph

METHOD = "clause-rules-1"
SECTION = re.compile(
    r"^(?:§\s*|(?:section|article)\s+)?(\d+(?:\.\d+)*)(?:[.)]|\s)", re.IGNORECASE
)
REF = re.compile(
    r"(?:§\s*|\b(?:section|paragraph|article)\s+)(\d+(?:\.\d+)*)", re.IGNORECASE
)
DELETE = re.compile(
    r"\b(?:delete|erase|return|destroy|destruction|deletion)\b", re.IGNORECASE
)
RETAIN = re.compile(
    r"\b(?:may|permitted to|entitled to|can)\s+(?:also\s+)?(?:retain|keep|maintain|preserve)\b",
    re.IGNORECASE,
)
ACTOR = re.compile(
    r"\b(recipient|receiv\w*(?: party)?|disclos\w*(?: party)?)\s+(?:must|may|shall|will|can|is required|is permitted)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Unit:
    id: str
    start: int
    end: int
    section: str
    text: str


def digest(text):
    return sha256(text.encode()).hexdigest()


def units(text):
    """Keep heading with first sentence. Offsets count Unicode code points."""
    spans = []
    section = ""
    pending = None
    for line in re.finditer(r"[^\r\n]+", text):
        raw = line.group().strip()
        if not raw:
            continue
        first = line.start() + len(line.group()) - len(line.group().lstrip())
        match = SECTION.match(raw)
        if match:
            section = match[1]
        if (
            match
            and len(raw) < 80
            and not re.search(r"[.;:]$|\b(shall|may|must)\b", raw, re.IGNORECASE)
        ):
            if pending is None:
                pending = first
            continue
        i = first
        for cut in [
            m.end()
            for m in re.finditer(r"(?<=[a-zA-Z0-9)”])\.(?=\s+[A-Z“])", raw)
            if m.end() > 5
        ] + [len(raw)]:
            end = first + cut
            start = pending if pending is not None else i
            pending = None
            while start < end and text[start].isspace():
                start += 1
            while end - start > 920:
                split = text.rfind(" ", start + 360, start + 920)
                if split < 0:
                    split = start + 900
                spans.append((start, split, section))
                start = split
            if start < end:
                spans.append((start, end, section))
            i = end
    if pending is not None:
        spans.append((pending, len(text.rstrip()), section))
    return [Unit(f"c{n}", a, b, s, text[a:b]) for n, (a, b, s) in enumerate(spans)]


def actor(text):
    m = ACTOR.search(text)
    return (
        ("discloser" if m[1].lower().startswith("disclos") else "recipient")
        if m
        else None
    )


class ClauseExtractor:
    def __init__(self):
        self.warnings = []

    async def extract(self, document):
        text = document.text
        us = units(text)
        sections = {}
        terms = {}
        relations = {}
        entities = []
        for u in us:
            entities.append(
                dict(
                    name=u.id,
                    type="Clause",
                    properties=dict(start=u.start, end=u.end, section=u.section),
                )
            )
            if u.section:
                sections.setdefault(u.section, u)
            for m in re.finditer(
                r'[“"]([^"”\n]{2,48})[”"]\s+(?:shall\s+)?(?:means?|includes?)\b',
                u.text,
                re.IGNORECASE,
            ):
                terms[m[1].casefold()] = u

        def link(a, b, kind, trigger):
            if a == b:
                return
            if (
                actor(a.text)
                and actor(b.text)
                and actor(a.text) != actor(b.text)
                and kind in ("EXCEPTION_TO", "REFERENCES")
            ):
                self.warnings.append(
                    f"Different parties in {a.id} and {b.id}. Check the scope."
                )
                return
            start = a.start + a.text.index(trigger)
            assert a.start <= start < start + len(trigger) <= a.end
            relations[a.id, b.id, kind] = dict(
                type=kind,
                from_entity="clause:" + a.id,
                to_entity="clause:" + b.id,
                properties=dict(start=start, end=start + len(trigger), method=METHOD),
            )

        intro = None
        for i, u in enumerate(us):
            t = u.text
            for ref in REF.finditer(t):
                if ref.start() == 0 and u.section == ref[1]:
                    continue
                target = sections.get(ref[1])
                if not target:
                    self.warnings.append(f"Unresolved {ref[0]} in {u.id}.")
                else:
                    kind = (
                        "SURVIVES"
                        if re.search(r"\b(surviv\w+|continue\w*)\b", t, re.IGNORECASE)
                        else "REFERENCES"
                    )
                    link(u, target, kind, ref[0])
            retention = RETAIN.search(t)
            if retention:
                duty = next(
                    (
                        p
                        for p in reversed(us[:i])
                        if DELETE.search(p.text)
                        and not RETAIN.search(p.text)
                        and (
                            p.section == u.section
                            or any(r[1] == u.section for r in REF.finditer(p.text))
                            or any(r[1] == p.section for r in REF.finditer(t))
                        )
                    ),
                    None,
                )
                if duty:
                    link(u, duty, "EXCEPTION_TO", retention[0])
            if i and (
                m := re.match(
                    r"(?:however\b|except\b|provided[, ]|notwithstanding the foregoing|but\b)",
                    t,
                    re.IGNORECASE,
                )
            ):
                if us[i - 1].section == u.section:
                    link(u, us[i - 1], "QUALIFIES", m[0])
            if intro and re.match(r"^\(?[a-zivx]{1,4}[.)]\s", t, re.IGNORECASE):
                link(u, intro, "ITEM_OF", t.split()[0])
            else:
                intro = None
            if t.endswith(":"):
                intro = u
            for term, definition in terms.items():
                if term in {
                    "confidential information",
                    "agreement",
                    "receiving party",
                    "disclosing party",
                    "party",
                    "parties",
                }:
                    continue
                if m := re.search(r"\b" + re.escape(term) + r"\b", t, re.IGNORECASE):
                    link(u, definition, "USES_DEFINITION", m[0])
        return Extraction(entities=entities, relations=list(relations.values()))


def settings():
    return os.getenv("BOLT_URI", "bolt://127.0.0.1:7687"), (
        "trace",
        Path(".local/token").read_text().strip(),
    )


async def ingest(text, ns):
    uri, auth = settings()
    plugin = ClauseExtractor()
    async with SelfGraph(
        store=HydraDBStore(uri, auth=auth, connection_timeout=3),
        namespace=ns,
        extractor=plugin,
    ) as graph:
        result = await graph.insert.text(text, source_id=digest(text))
        return len(result.relations), plugin.warnings


QUERY = """MATCH (a)-[r:RELATES]->(b)
WHERE r.ns = $ns AND r.is_current = true AND (r.fa IN $ids OR r.tb IN $ids)
RETURN r.fa AS src, r.tb AS dst, r.etype AS kind, r.doc AS doc"""


async def query(statement, **args):
    uri, auth = settings()
    async with AsyncGraphDatabase.driver(
        uri, auth=auth, connection_timeout=3, max_transaction_retry_time=0
    ) as db:
        async with db.session(database="default") as session:
            return await (await session.run(statement, **args)).data()


async def edges(ns, us, ids):
    by = {u.id: u for u in us}
    rows = await query(QUERY, ns=ns, ids=["clause:" + i for i in ids])
    paths = []
    for row in rows:
        a, b = (row[k].removeprefix("clause:") for k in ("src", "dst"))
        p = json.loads(json.loads(row["doc"])["properties_json"])
        if (
            b not in by
            or not by[a].start <= p["start"] < p["end"] <= by[a].end
            or p["method"] != METHOD
        ):
            raise ValueError("Invalid edge provenance")
        paths.append(dict(src=a, dst=b, kind=row["kind"], **p))
    return paths
