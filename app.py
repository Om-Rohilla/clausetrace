"""Single-worker same-origin review service. Never accept a client-supplied namespace."""

import asyncio, time, uuid
from collections import defaultdict, deque
from dataclasses import asdict
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from graph import edges, query
from engine import Index
from cases import SAMPLES, CHECKS

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
traffic = defaultdict(deque)
slots = asyncio.Semaphore(2)


@app.middleware("http")
async def protect(request: Request, call_next):
    if request.method == "POST":
        length = request.headers.get("content-length", "")
        if not length.isdigit() or int(length) > 60000:
            return JSONResponse({"detail": "Use a shorter plain-text agreement."}, 413)
        if request.headers.get("sec-fetch-site") == "cross-site":
            return JSONResponse({"detail": "Open the workspace to run a check."}, 403)
        now = time.monotonic()
        key = request.client.host
        if len(traffic) >= 2048 and key not in traffic:
            key = "overflow"
        window = traffic[key]
        while window and window[0] < now - 60:
            window.popleft()
        if len(window) >= 24 or slots.locked():
            return JSONResponse(
                {"detail": "Review queue busy. Try again in a minute."}, 429
            )
        window.append(now)
    response = await call_next(request)
    response.headers.update(
        {
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        }
    )
    return response


class Review(BaseModel):
    text: str = Field(min_length=20, max_length=12000)
    claim: str = Field(min_length=8, max_length=350)


@app.get("/api/samples")
def samples():
    return {"samples": SAMPLES, "checks": CHECKS}


@app.post("/api/review")
async def review(body: Review):
    if (
        not body.text.strip()
        or "\x00" in body.text
        or len(body.claim.strip()) < 8
        or body.claim.rstrip().endswith("?")
    ):
        raise HTTPException(422, "Use plain text and a declarative claim.")
    async with slots:
        ns = "web" + uuid.uuid4().hex
        try:
            idx = await asyncio.to_thread(Index, body.text, ns)
        except (ValueError, OverflowError):
            raise HTTPException(422, "Unsupported text. Try shorter English clauses.")
        if len(idx.us) > 180:
            raise HTTPException(422, "Limit this review to 180 passages.")
        try:
            await idx.persist()
            result = await idx.answer(body.claim, k=3)
            if result["error"] == "provider":
                raise HTTPException(503, "Local model unavailable. Retry this check.")
            # The analyst can follow survival links outside the model context.
            result["related"] = []
            linked = {
                p["src"]
                for p in result.get("paths", [])
                if p["kind"] == "EXCEPTION_TO"
                and (p["src"] in result["cite"] or p["dst"] in result["cite"])
            }
            if linked:
                result["related"] = [
                    p
                    for p in await edges(ns, idx.us, sorted(linked))
                    if p["kind"] == "SURVIVES"
                    and p["dst"] in linked
                    and p["src"] not in result["ids"]
                ][:2]
            if idx.warnings or result["error"]:
                result["label"] = None
            return dict(
                version=idx.version,
                units=[asdict(u) for u in idx.us],
                warnings=idx.warnings,
                **{k: v for k, v in result.items() if k not in ("version", "raw")},
            )
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(
                503,
                "Graph unavailable. No finding was issued. Retry when HydraDB is ready.",
            ) from None
        finally:
            try:
                await query("MATCH (n) WHERE n.ns = $ns DETACH DELETE n", ns=ns)
            except Exception:
                raise HTTPException(
                    503,
                    "Graph unavailable. Cleanup could not be confirmed. Retry later.",
                ) from None


app.mount("/", StaticFiles(directory="static", html=True))
