"""Tests for FastAPI endpoints, validation, and security headers."""

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_serves_frontend_and_health_and_samples() -> None:
    root_res = client.get("/")
    assert root_res.status_code == 200
    assert "BriefReady" in root_res.text
    assert "Content-Security-Policy" in root_res.headers
    assert root_res.headers["X-Content-Type-Options"] == "nosniff"
    assert root_res.headers["X-Frame-Options"] == "DENY"

    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    assert health_res.headers["Cache-Control"] == "no-store"
    payload = health_res.json()
    assert payload["status"] == "ok"
    assert payload["offline_safe"] is True
    assert payload["storage"] == "none"

    samples_res = client.get("/api/samples")
    assert samples_res.status_code == 200
    assert len(samples_res.json()["samples"]) >= 3


def test_analyze_and_reply_endpoints_and_validation() -> None:
    empty_res = client.post("/api/analyze", json={"text": "   "})
    assert empty_res.status_code == 422

    ok_res = client.post("/api/analyze", json={"text": "Build a modern website quickly"})
    assert ok_res.status_code == 200
    assert ok_res.headers["Cache-Control"] == "no-store"
    data = ok_res.json()
    assert data["grounding"]["percent_traced"] == 100.0
    assert len(data["questions"]) == 7

    reply_res = client.post(
        "/api/reply-update",
        json={
            "original_text": "Build a modern website quickly",
            "reply_text": "Launch date is June 10, 2026. Budget: $3,000.",
        },
    )
    assert reply_res.status_code == 200
    diff = reply_res.json()
    assert diff["resolved_count"] == 2
