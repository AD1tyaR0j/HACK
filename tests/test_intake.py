"""WhatsApp chat import, voice notes, document intake (Round 3 features)."""
import base64
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.engine import chat, document, llm
from app.main import app

FX = Path(__file__).parent / "fixtures"
client = TestClient(app)
CHAT = (FX / "whatsapp_chat.zip")

ANDROID = """04/12/2026, 10:15 am - Messages and calls are end-to-end encrypted.
04/12/2026, 10:16 am - Meera Shah: Hi! Mujhe apne cafe ke liye ek website chahiye
04/12/2026, 10:16 am - Meera Shah: Pages: Home, Menu, Gallery, Contact
shayad ek blog bhi
04/12/2026, 10:20 am - Rahul Dev: Sure! Budget aur deadline kya hai?
04/12/2026, 10:25 am - Meera Shah: Budget Rs. 30,000. Launch by 10 January 2027
04/12/2026, 10:26 am - Meera Shah: <Media omitted>
05/12/2026, 9:00 am - Meera Shah: Sorry change of plan, budget 35,000 rupees. Blog nahi chahiye.
05/12/2026, 9:01 am - Rahul Dev: Noted"""
IOS = """[04/12/26, 10:16:02 AM] Meera Shah: Need a website for my cafe
[04/12/26, 10:17:10 AM] Rahul Dev: Budget?
[04/12/26, 10:18:44 AM] Meera Shah: Budget is $500‎"""


def test_parse_android_and_ios_formats():
    msgs = chat.parse(ANDROID)
    assert len(msgs) == 7 and msgs[1]["text"].endswith("shayad ek blog bhi")  # continuation line kept
    assert [m["sender"] for m in chat.parse(IOS)] == ["Meera Shah", "Rahul Dev", "Meera Shah"]
    assert chat.is_chat(ANDROID) and not chat.is_chat("Need a website please")


def test_latest_message_wins_and_provenance():
    r = chat.review_chat(ANDROID)
    assert r.client == "Meera Shah"  # picked automatically: her messages hold the requirements
    vals = {(i.slot, i.value): i for i in r.review.items}
    assert ("budget", "35,000 rupees") in vals and ("budget", "Rs. 30,000") not in vals
    blog = [i for i in r.review.items if i.slot == "features" and i.value.lower() == "blog"]
    assert len(blog) == 1 and blog[0].excluded  # "maybe a blog" then "blog nahi chahiye"
    assert {s.value for s in r.superseded} >= {"Rs. 30,000", "blog"}
    msg = r.messages[r.item_message[vals[("budget", "35,000 rupees")].id]]
    assert msg.time.startswith("05/12/2026") and msg.from_client
    assert all(not m.text.startswith("Sure") for m in r.messages if m.from_client)  # freelancer ignored


def test_choose_client_and_errors():
    assert chat.review_chat(ANDROID, client="Rahul Dev").client == "Rahul Dev"
    with pytest.raises(ValueError):
        chat.review_chat(ANDROID, client="Nobody")
    with pytest.raises(ValueError):
        chat.review_chat("just some text")


def test_zip_with_voice_note(monkeypatch):
    heard = "Also, we need online table booking. The launch date is now 20 January 2027."
    monkeypatch.setattr(llm, "transcriber", lambda: (lambda audio, name: heard))
    text, audio = chat.from_upload("chat.zip", CHAT.read_bytes())
    assert any(n.endswith(".opus") for n in audio)
    r = chat.review_chat(text, audio=audio)
    voice = [m for m in r.messages if m.kind == "voice"]
    assert voice and voice[0].text == heard
    vals = {(i.slot, i.value) for i in r.review.items}
    assert ("deadline", "20 January 2027") in vals and ("features", "table booking") in vals
    assert any("transcribed by AI" in w for w in r.review.warnings)


def test_voice_note_without_ai_is_skipped_with_warning(monkeypatch):
    monkeypatch.setattr(llm, "transcriber", lambda: None)
    text, audio = chat.from_upload("chat.zip", CHAT.read_bytes())
    r = chat.review_chat(text, audio=audio)
    assert any("skipped" in w for w in r.review.warnings)


def test_pdf_pages_are_cited():
    r = document.review_document("brief.pdf", (FX / "brief.pdf").read_bytes())
    assert r.kind == "pdf" and [p.label for p in r.pages] == ["Page 1", "Page 2", "Page 3"]
    page = lambda it: next(p.n for p in r.pages if p.start <= it.evidence.start <= p.end)  # noqa: E731
    got = {i.value: page(i) for i in r.review.items if i.evidence}
    assert got["Rs. 50,000"] == 3 and got["contact form"] == 2 and got["website"] == 1
    for i in r.review.items:  # every quote is in the document text
        assert r.review.original[i.evidence.start:i.evidence.end] == i.evidence.quote


def test_docx_sections():
    r = document.review_document("brief.docx", (FX / "brief.docx").read_bytes())
    assert r.kind == "docx" and [p.label for p in r.pages] == ["Online store brief", "Scope", "Dates"]
    assert any(i.slot == "platform" and i.value == "Shopify" for i in r.review.items)


def test_image_uses_ocr_and_warns(monkeypatch):
    monkeypatch.setattr(llm, "ocr_available", lambda: True)
    monkeypatch.setattr(llm, "ocr", lambda data, mime: "We need an online store. Budget is Rs. 60,000.")
    r = document.review_document("shot.png", b"\x89PNG fake")
    assert r.ocr and r.kind == "image" and any("read from the image" in w for w in r.review.warnings)
    monkeypatch.setattr(llm, "ocr_available", lambda: False)
    with pytest.raises(ValueError):
        document.review_document("shot.png", b"\x89PNG fake")


def test_ocr_dedupes_repeated_fragments():
    assert llm.dedupe_lines("Budget is Rs. 60,000.\nBudget is Rs.\nUse Shopify.") == "Budget is Rs. 60,000.\nUse Shopify."


def test_bad_files_are_rejected():
    with pytest.raises(ValueError):
        document.review_document("x.exe", b"MZ")
    with pytest.raises(ValueError):
        document.review_document("x.pdf", b"%PDF-1.4 broken")


def test_endpoints():
    b64 = base64.b64encode((FX / "brief.pdf").read_bytes()).decode()
    assert client.post("/api/document", json={"filename": "brief.pdf", "data_b64": b64}).status_code == 200
    assert client.post("/api/document", json={"filename": "brief.pdf", "data_b64": "!!notbase64"}).status_code == 422
    r = client.post("/api/chat-import", json={"text": ANDROID})
    assert r.status_code == 200 and r.json()["client"] == "Meera Shah"
    assert client.post("/api/chat-import", json={}).status_code == 422


def test_ocr_retries_once_on_rate_limit(monkeypatch):
    import httpx
    calls = []

    def fake_post(self, payload):
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(429, headers={"retry-after": "1"})
        return httpx.Response(200, json={"choices": [{"message": {"content": "Budget is Rs. 60,000."}}]})
    monkeypatch.setenv("LLM_API_KEY", "x")
    monkeypatch.setenv("LLM_PROVIDER", "groq")
    monkeypatch.setattr(llm.OpenAICompatible, "_post", fake_post)
    monkeypatch.setattr(llm.time, "sleep", lambda s: None)
    assert llm.ocr(b"img", "image/png") == "Budget is Rs. 60,000." and len(calls) == 2
