"""All decisions and statistics can be recomputed without downloading models."""

import json
import sys
from pathlib import Path

import numpy as np

from engine import LABELS

from ..reader_audit import require
from ..report import hits, stats
from ..run import lines, sha
from .inputs import ARMS, passages, tag, windows
from .model import MODELS


def ledger(root, name, expected):
    header, *batches = lines(root / f"{name}.jsonl")
    require(
        header["model"] == name
        and header["revision"] == MODELS[name][0]
        and header["runner"] == sha(Path(__file__).with_name("infer.py")),
        "Wrong checkpoint or code",
    )
    probs = {}
    for b in batches:
        require(b["ms"] >= 0, "Invalid timing")
        for key, p in b["rows"]:
            require(
                key not in probs
                and len(p) == 3
                and all(0 <= v <= 1 for v in p)
                and abs(sum(p) - 1) < 1e-5,
                "Invalid or duplicate window",
            )
            probs[key] = p
    require(probs.keys() == expected, "Missing or unexpected window")
    return probs, {
        "jobs": header["jobs"],
        "windows": len(probs),
        "batch_seconds": round(sum(b["ms"] for b in batches) / 1000, 3),
        "device": header["device"],
    }


def read(root, stage, styles, models):
    layout = json.loads((root / "layout.json").read_text())
    rows = []
    expected = set()
    gold = {
        d["id"]: d
        for d in json.loads(Path("data/contract-nli/dev.json").read_text())["documents"]
    }
    for d, k, q, by, arms in passages(stage):
        info = layout[str(d)]
        sizes = info["sizes"]
        require(
            by.keys() == sizes.keys() and all(n > 0 for n in sizes.values()),
            "Invalid layout",
        )
        ann = gold[d]["annotation_sets"][0]["annotations"][k]
        spans = ann["spans"]
        for a, ids in arms.items():
            found = hits(gold[d], spans, by, ids)
            for s in styles:
                question = info["questions"][k]
                tags = [tag(d, k, w) for w in windows(ids, sizes, question, s)]
                expected.update(tags)
                rows.append(
                    (
                        d,
                        k,
                        a,
                        s,
                        tags,
                        LABELS.index(ann["choice"]),
                        len(found) / len(spans) if spans else None,
                        sum(sizes[i] for i in ids) + (question + 3) * len(tags),
                    )
                )
    probs = {}
    metrics = {}
    for m in models:
        probs[m], metrics[m] = ledger(root, m, expected)
    require(len({v["jobs"] for v in metrics.values()}) == 1, "Mismatched inputs")
    if len(probs) == 2:
        probs["mean"] = {
            t: [(x + y) / 2 for x, y in zip(probs["weighted"][t], probs["standard"][t])]
            for t in expected
        }
    return rows, probs, metrics


def predict(p, tags, threshold):
    if not tags:
        return 3
    best = max((p[t] for t in tags), key=lambda r: max(r[:2]))
    return int(best[1] > best[0]) if max(best[:2]) > threshold else 2


def evaluate(rows, probs, arm, style, model, threshold):
    cm = [[0] * 4 for _ in LABELS]
    answers = {}
    recall = []
    tokens = 0
    for d, k, a, s, tags, y, ev, n in rows:
        if arm != a or style != s:
            continue
        pred = predict(probs[model], tags, threshold)
        answers[d, k] = (pred, int(pred == y))
        cm[y][pred] += 1
        if ev is not None:
            recall.append(ev)
        tokens += n
    return {
        "correct": sum(x[1] for x in answers.values()),
        "total": len(answers),
        **stats(cm),
        "mean_recall": float(np.mean(recall)),
        "with_evidence": len(recall),
        "tokens": tokens,
    }, answers


def pilot(root):
    styles = ["packed", "single"]
    rows, p, metrics = read(root, "pilot", styles, MODELS)
    trials = []
    for model in p:
        for style in styles:
            for t in range(4, 10):
                recipe = {"model": model, "style": style, "threshold": t / 10}
                result, _ = evaluate(rows, p, "dense", **recipe)
                require(result["total"] == 187, "Incomplete pilot")
                trials.append({**recipe, **result})
    best = max(
        trials,
        key=lambda r: (
            r["correct"],
            r["macro_f1"],
            r["model"] != "mean",
            r["style"] == "packed",
            -r["threshold"],
        ),
    )
    return {
        "choice": {k: best[k] for k in recipe},
        "metrics": metrics,
        "trials": trials,
    }


def paired(dense, other):
    require(dense.keys() == other.keys(), "Pair mismatch")
    delta = np.array([other[i][1] - dense[i][1] for i in dense]).reshape(-1, 17)
    rng = np.random.default_rng(42)
    samples = rng.choice(delta.mean(axis=1), size=(5000, len(delta))).mean(axis=1)
    return {
        "wins": int((delta > 0).sum()),
        "losses": int((delta < 0).sum()),
        "ties": int((delta == 0).sum()),
        "changed_labels": sum(other[i][0] != dense[i][0] for i in dense),
        "delta_pp": float(100 * delta.mean()),
        "interval_pp": (100 * np.quantile(samples, [0.025, 0.975])).tolist(),
    }


def compare(root, choice):
    models = MODELS if choice["model"] == "mean" else [choice["model"]]
    rows, p, metrics = read(root, "compare", [choice["style"]], models)
    results = {}
    answers = {}
    for arm in ARMS:
        results[arm], answers[arm] = evaluate(rows, p, arm, **choice)
        require(results[arm]["total"] == 850, "Incomplete comparison")
    return {
        "metrics": metrics,
        "arms": results,
        "against_dense": {a: paired(answers["dense"], answers[a]) for a in ARMS[1:]},
    }


def save(path, data, check):
    rendered = json.dumps(data, indent=2, allow_nan=False) + "\n"
    if check or path.exists():
        require(path.read_text() == rendered, f"Drift in {path}")
    else:
        path.write_text(rendered)


def main(mode, root):
    require(mode in ("pilot", "compare", "check"), "Unknown stage")
    study = pilot(root / "pilot")
    check = mode == "check"
    save(root / "selection.json", study, check)
    save(root / "choice.json", study["choice"], check)
    print(study["choice"], max(t["correct"] for t in study["trials"]), "/ 187")
    if mode != "pilot":
        results = compare(root / "compare", study["choice"])
        save(root / "results.json", results, check)
        for arm, r in results["arms"].items():
            print(arm, r["correct"], "/ 850", results["against_dense"].get(arm, ""))


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
