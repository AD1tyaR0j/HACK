"""Scopelight API + static UI. Stateless: nothing is stored server-side."""
from __future__ import annotations

import mimetypes
import os
import time
from collections import deque
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

import base64
import binascii

from .engine import agent, chat, document, estimate, llm, pipeline, proposal, scope
from .engine.evaluate import DATASETS, available, run_eval
from .engine.models import (AgentRequest, AgentResponse, ChatRequest, ChatResponse, DocumentRequest, DocumentResponse,
                            EstimateRequest, EstimateResponse, Proposal, ProposalRequest, Review, ReviewRequest,
                            ScopeRequest, ScopeResponse, SealRequest, UpdateRequest, UpdateResponse, VerifyRequest)

STATIC = Path(__file__).parent / "static"
mimetypes.add_type("application/manifest+json", ".webmanifest")

app = FastAPI(title="Scopelight", version="1.1.0", docs_url="/api/docs", redoc_url=None)
app.add_middleware(GZipMiddleware, minimum_size=800)  # HTML, JS, CSS and JSON compress 3-5x

_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
if _origins:
    app.add_middleware(CORSMiddleware, allow_origins=_origins, allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type"])


# ---- rate limiting: sliding window per client IP on POST /api/* (in memory; one instance)
RATE_LIMIT = int(os.getenv("RATE_LIMIT_PER_MIN", "60"))
TRUST_PROXY = os.getenv("TRUST_PROXY", "") == "1"
_hits: dict[str, deque] = {}


def _client_ip(request: Request) -> str:
    if TRUST_PROXY:
        fwd = request.headers.get("x-forwarded-for", "")
        if fwd:
            return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    if RATE_LIMIT > 0 and request.method == "POST" and request.url.path.startswith("/api/"):
        now = time.monotonic()
        if len(_hits) > 10_000:  # drop idle clients so memory stays bounded
            for k in [k for k, q in _hits.items() if not q or now - q[-1] > 60]:
                del _hits[k]
        q = _hits.setdefault(_client_ip(request), deque())
        while q and now - q[0] > 60:
            q.popleft()
        if len(q) >= RATE_LIMIT:
            retry = max(1, int(60 - (now - q[0])) + 1)
            return JSONResponse({"detail": [{"msg": f"Too many requests. Try again in {retry}s."}]},
                                status_code=429, headers={"Retry-After": str(retry)})
        q.append(now)
    return await call_next(request)


@app.middleware("http")
async def security_headers(request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    path = request.url.path
    if path.startswith("/api"):
        cache = "no-store"
    elif path.startswith("/static/vendor/") or path.endswith((".png", ".svg")):
        cache = "public, max-age=2592000, immutable"  # pinned library and icons: cache for 30 days
    else:
        cache = "no-cache"  # revalidate with ETag, so new deploys show up at once
    resp.headers.setdefault("Cache-Control", cache)
    return resp


@app.get("/api/health")
def health() -> dict:
    client = llm.from_env()
    info = {"ok": True, "version": app.version, "llm_available": client is not None}
    if client is not None:  # provider and model only, never the key
        s = llm.settings()
        info["llm"] = {"provider": s["provider"], "model": s["model"]}
    info["voice_notes"] = llm.transcriber() is not None
    info["image_ocr"] = llm.ocr_available()
    return info


@app.post("/api/review", response_model=Review)
def review(req: ReviewRequest) -> Review:
    return pipeline.review(req.text, use_llm=req.use_llm)


@app.post("/api/update", response_model=UpdateResponse)
def update(req: UpdateRequest) -> UpdateResponse:
    return pipeline.update(req.original, req.reply, req.questions, use_llm=req.use_llm)


@app.post("/api/agent", response_model=AgentResponse)
def run_agent(req: AgentRequest) -> AgentResponse:
    return agent.run(req.text, goal=req.goal, reply=req.reply, questions=req.questions, use_llm=req.use_llm)


@app.post("/api/estimate", response_model=EstimateResponse)
def make_estimate(req: EstimateRequest) -> EstimateResponse:
    r = pipeline.review(req.text, use_llm=req.use_llm)
    return estimate.estimate(r, req.rate, req.currency, req.hours_per_week)


@app.post("/api/scope-check", response_model=ScopeResponse)
def scope_check(req: ScopeRequest) -> ScopeResponse:
    return scope.check(req.agreed, req.message)


def _b64(data: str) -> bytes:
    try:
        return base64.b64decode(data.split(",", 1)[-1], validate=True)
    except (binascii.Error, ValueError) as e:
        raise HTTPException(422, "The file could not be decoded") from e


@app.post("/api/chat-import", response_model=ChatResponse)
def chat_import(req: ChatRequest) -> ChatResponse:
    """WhatsApp chat (.txt, or .zip exported 'with media' so voice notes can be transcribed)."""
    try:
        if req.data_b64:
            text, audio = chat.from_upload(req.filename, _b64(req.data_b64))
        elif req.text:
            text, audio = req.text, {}
        else:
            raise ValueError("Upload a chat file or paste the chat")
        return chat.review_chat(text, client=req.client, audio=audio, use_llm=req.use_llm)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e


@app.post("/api/document", response_model=DocumentResponse)
def document_intake(req: DocumentRequest) -> DocumentResponse:
    try:
        return document.review_document(req.filename, _b64(req.data_b64), use_llm=req.use_llm)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e


@app.post("/api/proposal", response_model=Proposal)
def make_proposal(req: ProposalRequest) -> Proposal:
    from datetime import date
    r = pipeline.review(req.text)
    start = date.fromisoformat(req.start) if req.start else None
    return proposal.build(r, req.rate, req.currency, req.hours_per_week, start=start, price=req.price,
                          freelancer=req.freelancer, client=req.client)


@app.post("/api/proposal/seal")
def seal_proposal(req: SealRequest) -> dict:
    return proposal.seal(req.proposal, req.signer)  # nothing is stored: the seal travels with the proposal


@app.post("/api/proposal/verify")
def verify_proposal(req: VerifyRequest) -> dict:
    return proposal.verify(req.proposal, req.signer, req.signed_at, req.seal)


@app.get("/proposal", include_in_schema=False)
def proposal_page() -> FileResponse:
    return FileResponse(STATIC / "proposal.html")


@app.get("/answer", include_in_schema=False)
def answer_page() -> FileResponse:
    return FileResponse(STATIC / "answer.html")  # the questions travel in the URL fragment, never to the server


@lru_cache(maxsize=4)
def _eval_cached(name: str) -> dict:
    return run_eval(DATASETS[name][0])  # datasets are fixed at deploy time, so compute once


@app.get("/api/eval/sets")
def eval_sets() -> list[dict]:
    return available()


@app.get("/api/eval")
def evaluation(set: str = "dev") -> dict:
    if set not in DATASETS or not DATASETS[set][0].exists():
        raise HTTPException(404, f"dataset {set!r} not available")
    try:
        return {"set": set, "description": DATASETS[set][1], **_eval_cached(set)}
    except ValueError as e:
        raise HTTPException(404, str(e)) from e


@app.get("/eval", include_in_schema=False)
def eval_page() -> FileResponse:
    return FileResponse(STATIC / "eval.html")


@app.get("/", include_in_schema=False)
def landing() -> FileResponse:
    return FileResponse(STATIC / "landing.html")


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> FileResponse:
    return FileResponse(STATIC / "icon-32.png", media_type="image/png")


@app.get("/login", include_in_schema=False)
@app.get("/signup", include_in_schema=False)
def auth_page() -> FileResponse:
    return FileResponse(STATIC / "auth.html")  # accounts live in the browser; the server stores nothing


@app.get("/app", include_in_schema=False)
def workspace() -> FileResponse:
    return FileResponse(STATIC / "app.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
