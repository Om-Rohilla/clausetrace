"""Batched local inference. Sees token pairs only. No benchmark loader."""

import json
import sys
import time
from pathlib import Path

import torch
import transformers
from transformers import BertForSequenceClassification

from .model import MODELS, assets, digest


@torch.inference_mode()
def run(root, name):
    torch.set_num_threads(3)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    jobs = root / "jobs.json"
    fingerprint = {
        "jobs": digest(jobs),
        "device": device,
        "model": name,
        "revision": MODELS[name][0],
        "torch": torch.__version__,
        "transformers": transformers.__version__,
        "runner": digest(Path(__file__)),
    }
    out = root / (name + ".jsonl")
    offset = 0
    if out.exists():
        header, *batches = map(json.loads, out.read_text().splitlines())
        if header != fingerprint:
            raise ValueError("Cannot resume a different trial")
        offset = sum(len(b["rows"]) for b in batches)
    else:
        out.write_text(json.dumps(fingerprint) + "\n")
    pairs = sorted(json.loads(jobs.read_text()).items(), key=lambda x: len(x[1][0]))
    if offset == len(pairs):
        return
    model = (
        BertForSequenceClassification.from_pretrained(
            assets(name), local_files_only=True, use_safetensors=True
        )
        .eval()
        .to(device)
    )
    if [model.config.id2label[i] for i in range(3)] != [
        "Entailment",
        "Contradiction",
        "NotMentioned",
    ]:
        raise ValueError("Unrecognized classifier")
    print(name, device, len(pairs), offset, flush=True)
    with out.open("a") as f:
        while offset < len(pairs):
            tick = time.perf_counter()
            width = ((len(pairs[offset][1][0]) + 63) // 64) * 64
            batch = []
            for tag, (tokens, cut) in pairs[offset : offset + min(64, 4096 // width)]:
                if len(tokens) > width:
                    break
                n = len(tokens)
                batch.append(
                    [
                        tokens + [0] * (width - n),
                        [1] * n + [0] * (width - n),
                        [0] * cut + [1] * (n - cut) + [0] * (width - n),
                    ]
                )
            ids, mask, types = torch.tensor(
                batch, dtype=torch.long, device=device
            ).unbind(1)
            p = (
                model(input_ids=ids, attention_mask=mask, token_type_ids=types)
                .logits.softmax(-1)
                .cpu()
                .tolist()
            )
            rows = [[pairs[offset + i][0], row] for i, row in enumerate(p)]
            f.write(
                json.dumps(
                    {"ms": round(1000 * (time.perf_counter() - tick), 3), "rows": rows},
                    allow_nan=False,
                    separators=(",", ":"),
                )
                + "\n"
            )
            f.flush()
            offset += len(batch)
            if offset % 500 < len(batch) or offset == len(pairs):
                print(offset, flush=True)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    for name in sys.argv[2:]:
        run(root, name)
