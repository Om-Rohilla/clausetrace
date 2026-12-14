"""Versioned, claim-independent dependency review over two real HydraDB graphs."""

import uuid
from collections import defaultdict, deque

import graph


class Unsupported(ValueError):
    """The numbered-section comparison has no safe alignment."""


def split(text):
    us = graph.units(text)
    if not us or len(us) > 180:
        raise Unsupported("Use 1 to 180 passages per agreement.")
    groups = {}
    for u in us:
        if not u.section:
            continue
        if graph.SECTION.match(u.text) and u.section in groups:
            raise Unsupported(
                "Repeated section numbers. Give each heading a unique number before tracing."
            )
        groups.setdefault(u.section, []).append(u)
    if not groups:
        raise Unsupported(
            "Impact tracing needs numbered sections. You can still run a claim check."
        )
    return us, groups


def unresolved(groups):
    issues = []
    for section, items in groups.items():
        for u in items:
            for m in graph.REF.finditer(u.text):
                if m[1] not in groups:
                    issues.append(
                        {
                            "section": section,
                            "target": m[1],
                            "start": u.start + m.start(),
                            "end": u.start + m.end(),
                        }
                    )
    return issues


async def snapshot(text, us, groups):
    ns = "impact" + uuid.uuid4().hex
    try:
        count, warnings = await graph.ingest(text, ns)
        rows = await graph.edges(ns, us, [u.id for u in us])
        if len(rows) != count:
            raise RuntimeError("Incomplete graph read")
        by = {u.id: u for u in us}
        links = []
        for edge in sorted(
            rows, key=lambda p: (p["start"], p["src"], p["dst"], p["kind"])
        ):
            a, b = by[edge["src"]], by[edge["dst"]]
            if not a.section or not b.section or a.section == b.section:
                continue
            links.append({**edge, "source": a.section, "target": b.section})
        return {
            "version": graph.digest(text),
            "links": links,
            "warnings": warnings,
            "issues": unresolved(groups),
            "sections": [
                {"number": n, "start": g[0].start, "end": g[-1].end}
                for n, g in groups.items()
            ],
            "unnumbered": sum(not u.section for u in us),
        }
    finally:
        await graph.query("MATCH (n) WHERE n.ns = $ns DETACH DELETE n", ns=ns)


def paths(snapshot, roots):
    """Shortest section paths in either traversal direction, retaining stored orientation."""
    adj = defaultdict(list)
    for i, e in enumerate(snapshot["links"]):
        a, b = e["source"], e["target"]
        adj[a].append((b, i))
        adj[b].append((a, i))
    seen = set(roots)
    queue = deque((n, []) for n in roots)
    found = []
    while queue:
        n, path = queue.popleft()
        for target, i in adj[n]:
            if target in seen:
                continue
            seen.add(target)
            route = path + [i]
            found.append({"number": target, "path": route})
            queue.append((target, route))
    return found


def sections(text, snap):
    return {s["number"]: text[s["start"] : s["end"]] for s in snap["sections"]}


async def trace(before, after):
    left = split(before)
    right = split(after)
    original = await snapshot(before, *left)
    draft = await snapshot(after, *right)
    a, b = sections(before, original), sections(after, draft)
    removed = [i for i in a if i not in b]
    added = [i for i in b if i not in a]
    edited = [i for i in a if i in b and a[i] != b[i]]
    original["affected"] = paths(original, removed + edited)
    draft["affected"] = paths(draft, added + edited)
    return {
        "original": original,
        "draft": draft,
        "removed": removed,
        "added": added,
        "edited": edited,
        "run": uuid.uuid4().hex,
        "query": graph.QUERY,
    }
