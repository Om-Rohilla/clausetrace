"""Pinned model assets. Does not import Torch during offline audit."""

import hashlib
import subprocess
from pathlib import Path

REPO = "Agreemind/contractnli-legalbert-nda-"
MODELS = {
    "weighted": (
        "bfa672c59623ed61291c9a35760e42ae2ecc0a04",
        "267085b2b3255bbc2ecb57f28306ce33fac7385b4f1d9cfaa07ae68e28a330da",
    ),
    "standard": (
        "aa070752a7f75428d2cac9635b7eec0f1dd06511",
        "89dea2fd0086c71a71229e6f4bca486a09aa4d576e68a70d399f13152e3b64ca",
    ),
}
TOKEN_SHA = "7abd81df2f5341c615cf309211e4796d0b9f1fffb10a64ea732d1d0b77747063"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def assets(name, download=False):
    revision, weights = MODELS[name]
    root = Path("models") / (REPO + name)
    for file, expected in {
        "model.safetensors": weights,
        "config.json": "281e53a43525838a8d90ded6e605be00d0022c745447fbf7cd7a9102c349ce28",
        "tokenizer.json": TOKEN_SHA,
    }.items():
        path = root / file
        if download and not path.exists():
            root.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".part")
            subprocess.run(
                [
                    "curl",
                    "-fsSL",
                    "--retry",
                    "3",
                    f"https://huggingface.co/{REPO}{name}/resolve/{revision}/{file}",
                    "-o",
                    str(tmp),
                ],
                check=True,
            )
            if digest(tmp) != expected:
                raise ValueError(file)
            tmp.replace(path)
        if digest(path) != expected:
            raise ValueError(file)
    return root


if __name__ == "__main__":
    for name in MODELS:
        assets(name, True)
