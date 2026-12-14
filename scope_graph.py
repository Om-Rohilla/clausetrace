"""Clause structure experiment. No question text or dataset dependencies in extraction."""

import json
import re

from selfgraph import Extraction, HydraDBStore, SelfGraph

import graph
from engine import Index, K

METHOD = "clause-scope-2"
ITEM = re.compile(
    r"^(?:\([a-z0-9]{1,4}\)|[a-zivx]{1,4}[.)]|\d+(?:\.\d+)+[.)]?|\d+[)])\s+", re.I
)
CLAUSE = re.compile(r"\bclause\s+(\d+(?:\.\d+)*)\b", re.I)
FOLLOW = re.compile(
    r"^(?:such\b|these\b|in (?:that|such) (?:case|event)|this (?:restriction|obligation|prohibition|exception)|provided\b|unless\b|except\b|however\b|notwithstanding the foregoing\b|subject to the foregoing\b|for (?:the )?avoidance of doubt\b)",
    re.I,
)
INTRO = re.compile(
    r"(?::|(?:the following|which|that|as follows|including|to the extent that)[,–—-]?)\s*$",
    re.I,
)
PRIORITY = {
    "EXCEPTION_TO": 0,
    "CONTINUES": 1,
    "ITEM_OF": 2,
    "QUALIFIES": 3,
    "REFERENCES": 4,
    "SURVIVES": 5,
    "USES_DEFINITION": 6,
}


class ScopeExtractor(graph.ClauseExtractor):
    async def extract(self, document):
        base = await super().extract(document)
        us = graph.units(document.text)
        sections = {}
        for u in us:
            if u.section:
                sections.setdefault(u.section, u)
        links = {(r.from_entity, r.to_entity, r.type): r for r in base.relations}

        def add(a, b, kind, match):
            roles = graph.actor(a.text), graph.actor(b.text)
            if a == b or (all(roles) and roles[0] != roles[1]):
                return
            key = ("clause:" + a.id, "clause:" + b.id, kind)
            links.setdefault(
                key,
                dict(
                    from_entity=key[0],
                    to_entity=key[1],
                    type=kind,
                    properties=dict(
                        start=a.start + match.start(),
                        end=a.start + match.end(),
                        method=METHOD,
                    ),
                ),
            )

        intro = None
        for i, u in enumerate(us):
            for m in CLAUSE.finditer(u.text):
                if m[1] in sections and m.start():
                    add(u, sections[m[1]], "REFERENCES", m)
            item = ITEM.match(u.text)
            if item and intro is not None:
                parent = us[intro]
                # A decimal list has to belong to the introducing section.
                if i - intro <= 10 and (
                    not item[0][0].isdigit()
                    or not parent.section
                    or u.section.startswith(parent.section + ".")
                ):
                    add(u, parent, "ITEM_OF", item)
                else:
                    intro = None
            elif not item:
                intro = None
            if i and not item and not graph.SECTION.match(u.text):
                prev = us[i - 1]
                if prev.section == u.section:
                    if m := FOLLOW.match(u.text):
                        add(u, prev, "QUALIFIES", m)
                    elif not re.search(r'[.;:!?][”"]?$', prev.text) and (
                        m := re.match(r"^[a-z][a-z'-]*\b", u.text)
                    ):
                        add(u, prev, "CONTINUES", m)
            if INTRO.search(u.text):
                intro = i
        return Extraction(entities=base.entities, relations=list(links.values()))


async def fetch(ns, by, seeds):
    if not seeds:
        return []
    rows = await graph.query(graph.QUERY, ns=ns, ids=["clause:" + s for s in seeds])
    result = []
    for r in rows:
        a, b = (r[x].removeprefix("clause:") for x in ("src", "dst"))
        props = json.loads(json.loads(r["doc"])["properties_json"])
        start, end = props["start"], props["end"]
        if (
            a not in by
            or b not in by
            or a == b
            or not {a, b}.intersection(seeds)
            or not by[a].start <= start < end <= by[a].end
            or r["kind"] not in PRIORITY
            or props["method"] not in (METHOD, graph.METHOD)
        ):
            raise ValueError("Invalid structural link")
        result.append(
            dict(
                src=a,
                dst=b,
                kind=r["kind"],
                start=start,
                end=end,
                method=props["method"],
            )
        )
    return sorted(result, key=lambda p: (p["src"], p["dst"], p["kind"]))


def proposals(links, seeds, ranked, depth):
    candidates = []
    for p in links:
        a, b, kind = p["src"], p["dst"], p["kind"]
        if (a in seeds) == (b in seeds):
            continue
        seed, target = (a, b) if a in seeds else (b, a)
        pos = seeds.index(seed)
        if pos >= depth or (b == seed and kind in ("ITEM_OF", "USES_DEFINITION")):
            continue
        # Preserve rank close to the top and prefer a governing clause to a loose reference.
        score = PRIORITY[kind] + pos + min(ranked.index(target), 40) / 20
        candidates.append((score, pos, target, seed))
    return sorted(candidates)


class ScopeIndex(Index):
    async def persist(self):
        uri, auth = graph.settings()
        extractor = ScopeExtractor()
        async with SelfGraph(
            store=HydraDBStore(uri, auth=auth, connection_timeout=3),
            namespace=self.ns,
            extractor=extractor,
        ) as db:
            result = await db.insert.text(self.text, source_id=self.version)
            self.count, self.warnings = len(result.relations), extractor.warnings

    async def retrieve(self, ranked, k=K, mode="graph"):
        if mode in ("dense", "disabled", "neighbor"):
            return await super().retrieve(ranked, k, mode)
        if mode not in ("narrow", "broad", "graph"):
            raise ValueError(mode)
        seeds = self.pack(ranked, k)
        links = await fetch(self.ns, self.by, seeds)
        return self.expand(ranked, seeds, links, k, mode)

    def expand(self, ranked, seeds, links, k, mode):
        depth, budget = (3, 2) if mode == "narrow" else (6, 4)
        ids = seeds[:]
        anchors = set(seeds[:2])
        extra = []
        for _, _, target, seed in proposals(links, seeds, ranked, depth):
            if target in ids or seed not in ids or len(extra) >= budget:
                continue
            # Both endpoints have to fit. Never accidentally introduce an unlinked passage.
            protected = anchors | {seed}
            proposed = self.pack(
                [i for i in seeds if i in protected] + extra + [target] + seeds, k
            )
            if not protected.union(extra, [target]) <= set(proposed):
                continue
            if len(set(seeds) - set(proposed)) > budget:
                continue
            ids = proposed
            extra.append(target)
            anchors = protected
        active = [p for p in links if p["src"] in ids and p["dst"] in ids]
        return dict(
            seeds=seeds,
            ids=ids,
            added=extra,
            displaced=[i for i in seeds if i not in ids],
            paths=active,
            rejected=[p for p in links if p not in active],
            context=sum(self.sizes[i] for i in ids),
        )
