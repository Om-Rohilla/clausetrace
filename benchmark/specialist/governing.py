"""Follow item-to-introduction edges at any dense rank, with bounded displacement."""

from engine import Index, K

POLICIES = ("governing", "extended")


def expand(seeds, sizes, links, policy):
    if policy not in POLICIES:
        raise ValueError("Unknown policy")
    candidates = []
    for link in links:
        a, b, kind = link["src"], link["dst"], link["kind"]
        if (a in seeds) == (b in seeds):
            continue
        origin, target = (a, b) if a in seeds else (b, a)
        pos = seeds.index(origin)
        if kind == "ITEM_OF" and origin == a:
            tier = 1
        elif pos < 3 and kind in ("EXCEPTION_TO", "CONTINUES"):
            tier = 0 if kind == "EXCEPTION_TO" else 1
        elif (
            policy == "extended"
            and pos < 3
            and (kind == "QUALIFIES" or (kind == "REFERENCES" and origin == a))
        ):
            tier = 2
        else:
            continue
        candidates.append((tier, pos, sizes[target], target, origin, kind))
    kept = seeds[:]
    anchors = set(seeds[:2])
    extra = []
    paths = []
    index = object.__new__(Index)
    index.sizes = sizes
    for _, _, _, target, origin, kind in sorted(candidates):
        if target in kept or origin not in kept or len(extra) >= 2:
            continue
        required = anchors | {origin, target} | set(extra)
        choice = index.pack(
            [i for i in seeds if i in required] + extra + [target] + seeds, K
        )
        if not required.issubset(choice) or len(set(seeds) - set(choice)) > 2:
            continue
        anchors.add(origin)
        extra.append(target)
        paths.append((origin, kind, target))
        kept = choice
    return kept, paths
