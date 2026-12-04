import json
import subprocess
import sys
from pathlib import Path

from app.engine import evaluate

ROOT = Path(__file__).resolve().parents[1]


def test_scrub_removes_contact_details():
    sys.path.insert(0, str(ROOT / "scripts"))
    from import_requests import scrub, split_blocks
    t = scrub("Mail me at priya.k@example.com or call +91 98765 43210, see www.mysite.in. Budget Rs. 40,000.")
    assert "[email]" in t and "[phone]" in t and "[link]" in t and "Rs. 40,000" in t
    assert split_blocks("one\n---\ntwo\n  ---  \nthree") == ["one", "two", "three"]


def test_unlabelled_rows_are_skipped(tmp_path):
    f = tmp_path / "real.jsonl"
    f.write_text(json.dumps({"id": "a", "text": "Build a modern website quickly",
                             "labels": {"project_type": "confirmed", "design": "unclear", "deadline": "unclear"}}) + "\n"
                 + json.dumps({"id": "b", "text": "Need an app", "labels": None}) + "\n")
    res = evaluate.run_eval(f)
    assert res["requests"] == 1 and res["unlabelled"] == 1 and res["metrics"]["slot_accuracy"] == 1.0


def test_import_cli(tmp_path, monkeypatch):
    src = tmp_path / "req.txt"
    src.write_text("Need a website asap\n---\nCall 9876543210 for a store\n")
    real = ROOT / "evals" / "real.jsonl"
    backup = real.read_text() if real.exists() else None
    try:
        if real.exists():
            real.unlink()
        out = subprocess.run([sys.executable, str(ROOT / "scripts" / "import_requests.py"), str(src)],
                             capture_output=True, text=True, check=True).stdout
        assert "Added 2" in out
        rows = [json.loads(l) for l in real.read_text().splitlines()]
        assert rows[1]["text"] == "Call [phone] for a store" and rows[0]["labels"] is None
    finally:
        if backup is None:
            real.unlink(missing_ok=True)
        else:
            real.write_text(backup)


def test_eval_api_sets():
    from fastapi.testclient import TestClient
    from app.main import app
    c = TestClient(app)
    names = [s["name"] for s in c.get("/api/eval/sets").json()]
    assert "dev" in names
    assert c.get("/api/eval?set=dev").json()["set"] == "dev"
    assert c.get("/api/eval?set=nope").status_code == 404
