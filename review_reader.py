"""Interactive policy only. Benchmark runners choose their own frozen configuration."""

import asyncio
import os

import httpx
from fastapi import HTTPException

import challenger
import engine

READER = os.getenv("CLAUSETRACE_READER", "original")
if READER not in {"original", "qwen"}:
    raise RuntimeError("CLAUSETRACE_READER must be original or qwen")

generation = asyncio.Lock()
QWEN_DIGEST = "d63f830f28d515fefea546f213fca7a75e9dd5176ef51a6deabc952d1c99a911"


async def check_revision():
    try:
        async with httpx.AsyncClient(timeout=5, trust_env=False) as client:
            response = await client.get("http://127.0.0.1:11434/api/tags")
            response.raise_for_status()
            if any(
                m["name"] == challenger.MODELS["qwen"] and m["digest"] == QWEN_DIGEST
                for m in response.json()["models"]
            ):
                return
    except (httpx.HTTPError, KeyError, TypeError, ValueError):
        pass
    raise HTTPException(
        503, "Verified local reader unavailable. No finding was issued."
    )


async def answer(idx, claim, expanded):
    # Keep short close readings legible. Use the study budget for longer agreements.
    limit = engine.K if expanded or len(idx.us) > engine.K else 3
    model = engine.MODEL
    if READER == "qwen":
        # Bound peak memory on the demo host. The API caps in-flight reviews at two.
        async with generation:
            await check_revision()
            model = challenger.MODELS[READER]
            result = await challenger.read(idx, claim, READER, k=limit)
    else:
        result = await challenger.read(idx, claim, READER, k=limit)
    return dict(result, model=model, passage_limit=limit)
