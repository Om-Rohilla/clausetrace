"""This boundary deliberately discards annotations and original filenames."""

from pathlib import Path
import json, hashlib

HASH = {
    "test": "460267b56052a2dc5aead98eb35eadef9e6734d5723d37b4a9790e410f812387",
    "dev": "310af7d661d2ab50ee3700169cef524c75f39fb296bbf5a515c229eb0f42e68e",
}


def strip(raw):
    return [(d["id"], d["text"]) for d in raw["documents"]], {
        k: v["hypothesis"] for k, v in raw["labels"].items()
    }


def load(split):
    raw = Path(f"data/contract-nli/{split}.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != HASH[split]:
        raise ValueError("Wrong split hash")
    docs, claims = strip(json.loads(raw))
    if len(docs) != {"dev": 61, "test": 123}[split] or len(claims) != 17:
        raise ValueError("Wrong split size")
    return docs, claims
