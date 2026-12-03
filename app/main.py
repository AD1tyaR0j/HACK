"""Scopelight API + static UI. Stateless: nothing is stored server-side."""
from __future__ import annotations

import mimetypes
import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .engine import llm, pipeline
from .engine.models import Review, ReviewRequest, UpdateRequest, UpdateResponse

STATIC = Path(__file__).parent / "static"
mimetypes.add_type("application/manifest+json", ".webmanifest")

app = FastAPI(title="Scopelight", version="0.1.0", docs_url="/api/docs", redoc_url=None)

_origins = [o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()]
if _origins:
    app.add_middleware(CORSMiddleware, allow_origins=_origins, allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type"])


@app.middleware("http")
async def security_headers(request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    resp.headers.setdefault("Cache-Control", "no-store" if request.url.path.startswith("/api") else "no-cache")
    return resp


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "llm_available": llm.from_env() is not None}


@app.post("/api/review", response_model=Review)
def review(req: ReviewRequest) -> Review:
    return pipeline.review(req.text, use_llm=req.use_llm)


@app.post("/api/update", response_model=UpdateResponse)
def update(req: UpdateRequest) -> UpdateResponse:
    return pipeline.update(req.original, req.reply, req.questions, use_llm=req.use_llm)


@app.get("/", include_in_schema=False)
def landing() -> FileResponse:
    return FileResponse(STATIC / "landing.html")


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> FileResponse:
    return FileResponse(STATIC / "icon-32.png", media_type="image/png")


@app.get("/app", include_in_schema=False)
def workspace() -> FileResponse:
    return FileResponse(STATIC / "app.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
