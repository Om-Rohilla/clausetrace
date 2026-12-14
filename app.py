"""Single-worker same-origin review service. Never accept a client-supplied namespace."""

import asyncio
import re
import time
import uuid
from collections import defaultdict, deque
from dataclasses import asdict

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator

import impact
import review_reader
from cases import CHECKS, SAMPLES
from engine import Index
from graph import edges, query

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
traffic = defaultdict(deque)
slots = asyncio.Semaphore(2)


HEADERS = {
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Content-Security-Policy": (
        "default-src 'self'; object-src 'none'; frame-ancestors 'none'; "
        "base-uri 'none'; form-action 'self'; worker-src 'none'"
    ),
}


@app.exception_handler(RequestValidationError)
async def invalid_input(request, exc):
    if request.url.path == "/api/impact":
        return JSONResponse(
            {
                "detail": "Use 20–12,000 plain text characters per version without hidden controls."
            },
            422,
        )
    # Framework validation details may contain the submitted agreement.
    return JSONResponse(
        {
            "detail": "Use 20–12,000 characters of plain text and a statement of 8–350 characters. Remove hidden control characters."
        },
        422,
    )


async def screen(request):
    headers = request.headers
    length = headers.get("content-length", "")
    if not re.fullmatch(r"[0-9]{1,5}", length) or int(length) > 60000:
        return JSONResponse({"detail": "Use a shorter plain-text agreement."}, 413)
    if (
        headers.get("content-type", "").split(";")[0].strip().lower()
        != "application/json"
        or headers.get("content-encoding", "identity") != "identity"
    ):
        return JSONResponse({"detail": "Send plain JSON."}, 415)
    origin = headers.get("origin")
    host = headers.get("host")
    allowed = {f"https://{host}"}
    if request.url.hostname in {"localhost", "127.0.0.1", "::1", "testserver"}:
        allowed.add(f"http://{host}")
    if headers.get("sec-fetch-site", "same-origin") != "same-origin" or (
        origin is not None and origin not in allowed
    ):
        return JSONResponse({"detail": "Open the workspace to run a check."}, 403)
    now = time.monotonic()
    key = request.client.host if request.client else "unknown"
    if len(traffic) >= 2048 and key not in traffic:
        key = "overflow"
    window = traffic[key]
    while window and window[0] < now - 60:
        window.popleft()
    if len(window) >= 24 or slots.locked():
        return JSONResponse(
            {"detail": "Review queue busy. Try again in a minute."},
            429,
            headers={"Retry-After": "60"},
        )
    window.append(now)
    async with asyncio.timeout(10):
        body = await request.body()
    if len(body) != int(length):
        return JSONResponse({"detail": "Incomplete request. Retry this check."}, 400)


@app.middleware("http")
async def protect(request: Request, call_next):
    response = None
    if request.method == "POST":
        try:
            response = await screen(request)
        except TimeoutError:
            response = JSONResponse(
                {"detail": "Upload timed out. Retry this check."}, 408
            )
    if response is None:
        response = await call_next(request)
    response.headers.update(HEADERS)
    return response


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    expanded: bool = False
    text: str = Field(min_length=20, max_length=12000)
    claim: str = Field(min_length=8, max_length=350)

    @field_validator("text", "claim")
    @classmethod
    def plain_text(cls, value):
        # Preserve offsets. Reject directional overrides instead of silently rewriting.
        if re.search(
            r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f\u202a-\u202e\u2066-\u2069]", value
        ):
            raise ValueError("Unsupported control character")
        return value


@app.get("/api/samples")
def samples():
    return {"samples": SAMPLES, "checks": CHECKS}


@app.post("/api/review")
async def review(body: Review):
    if (
        len(body.text.strip()) < 20
        or len(body.claim.strip()) < 8
        or body.claim.rstrip().endswith("?")
    ):
        raise HTTPException(422, "Use plain text and a declarative claim.")
    if slots.locked():
        raise HTTPException(
            429,
            "Review queue busy. Try again in a minute.",
            headers={"Retry-After": "60"},
        )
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
            result = await review_reader.answer(idx, body.claim, body.expanded)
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


class Change(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    before: str = Field(min_length=20, max_length=12000)
    after: str = Field(min_length=20, max_length=12000)

    @field_validator("before", "after")
    @classmethod
    def valid(cls, value):
        if len(value.strip()) < 20:
            raise ValueError("Empty agreement")
        return Review.plain_text(value)


@app.post("/api/impact")
async def analyze(change: Change):
    if slots.locked():
        raise HTTPException(
            429,
            "Review queue busy. Try again in a minute.",
            headers={"Retry-After": "60"},
        )
    async with slots:
        try:
            return await impact.trace(change.before, change.after)
        except impact.Unsupported as exc:
            raise HTTPException(422, str(exc)) from None
        except Exception:
            raise HTTPException(
                503,
                "HydraDB could not verify both versions. No impact report was issued. Retry later.",
            ) from None


app.mount("/", StaticFiles(directory="static", html=True))
