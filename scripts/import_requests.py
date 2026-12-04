"""Import real client requests into evals/real.jsonl (unlabelled), scrubbing obvious personal data.

Usage: python scripts/import_requests.py requests.txt [--source interviews]

requests.txt holds one request per block, blocks separated by a line containing only ---.
Emails, phone numbers and URLs are replaced with [email], [phone], [link]. Names and company names
can't be detected reliably: remove them yourself BEFORE importing. Then label with scripts/label.py.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / "evals" / "real.jsonl"

SCRUB = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[email]"),
    (re.compile(r"https?://\S+|www\.\S+"), "[link]"),
    (re.compile(r"(?<![\w.])(?:\+?\d[\d\s().-]{8,}\d)(?![\w.])"), "[phone]"),
]


def scrub(text: str) -> str:
    for pat, repl in SCRUB:
        text = pat.sub(repl, text)
    return text.strip()


def split_blocks(raw: str) -> list[str]:
    return [b.strip() for b in re.split(r"^\s*---\s*$", raw, flags=re.M) if b.strip()]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--source", default="collected", help="where these came from, e.g. interviews, survey")
    args = ap.parse_args()
    blocks = split_blocks(Path(args.file).read_text(encoding="utf-8"))
    existing = [json.loads(l) for l in REAL.read_text().splitlines() if l.strip()] if REAL.exists() else []
    seen = {r["text"] for r in existing}
    n = len(existing)
    added = 0
    with REAL.open("a", encoding="utf-8") as f:
        for b in blocks:
            text = scrub(b)
            if not text or text in seen or len(text) > 20000:
                continue
            n += 1
            added += 1
            f.write(json.dumps({"id": f"real-{n:03d}", "source": args.source, "text": text, "labels": None},
                               ensure_ascii=False) + "\n")
    print(f"Added {added} request(s) to {REAL.relative_to(ROOT)} ({n} total). Next: python scripts/label.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
