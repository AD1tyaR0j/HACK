"""Generate a SYNTHETIC test set of client requests with the configured LLM (disclosed as synthetic).

Usage: LLM_PROVIDER=groq LLM_API_KEY=... python scripts/generate_synthetic.py [--n 40]

Each request is written by the model from a persona x channel x style matrix. The model is never shown
Scopelight's fields, rules or word lists, and the rules must never be tuned on this set, so it stays an
unseen test. Requests are saved unlabelled to evals/synthetic.jsonl; the team labels them by hand with
`python scripts/label.py --set synthetic`.
"""
from __future__ import annotations

import argparse
import itertools
import json
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from app.engine import llm  # noqa: E402
from import_requests import scrub  # noqa: E402

OUT = ROOT / "evals" / "synthetic.jsonl"
PERSONAS = [
    "a yoga studio owner", "a small bakery owner", "an NGO volunteer coordinator", "a dentist clinic manager",
    "a college fest organising committee member", "a startup founder with a SaaS idea", "a wedding photographer",
    "a local gym owner", "a real-estate agent", "a restaurant owner", "a school principal", "a fashion boutique owner",
    "an event management company", "a coaching institute owner", "a plumbing business owner", "an online tutor",
    "a home-baker selling on Instagram", "a marketing agency PM forwarding a client's ask", "a travel agency",
    "a non-technical founder of a food-delivery idea",
]
CHANNELS = ["a WhatsApp message", "a short email", "an Upwork job post", "a LinkedIn DM"]
STYLES = [
    "very short and vague, as people really write when in a hurry",
    "medium length, mixing a few clear requirements with vague or hedged wishes",
    "detailed, with bullet points, but still leaving some decisions open",
    "casual Hinglish (Hindi words in Latin script mixed with English), informal",
]
PROMPT = """Write ONE realistic message that {persona} sends to a freelance developer, as {channel}.
Style: {style}.
It asks for a website, web app, mobile app or online store for their own business or project.
Write it exactly as a real person would: natural wording, typos allowed, no headings like "Requirements:" unless natural.
Use invented placeholder names only (no real people, companies, phone numbers or emails).
Return JSON: {{"text": "<the message>"}}"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=40)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default=str(OUT), help="output .jsonl (default: evals/synthetic.jsonl)")
    ap.add_argument("--prefix", default="syn", help="id prefix, e.g. fresh")
    ap.add_argument("--hinglish", action="store_true", help="only the Hinglish style")
    args = ap.parse_args()
    client = llm.from_env()
    if client is None:
        print("No LLM configured: set LLM_PROVIDER and LLM_API_KEY.")
        return 1
    out = Path(args.out)
    styles = [s for s in STYLES if "Hinglish" in s] if args.hinglish else STYLES
    combos = list(itertools.product(PERSONAS, CHANNELS, styles))
    random.Random(args.seed).shuffle(combos)
    existing = [json.loads(l) for l in out.read_text().splitlines() if l.strip()] if out.exists() else []
    seen = {r["text"] for r in existing}
    n0 = len(existing)
    made = 0
    with out.open("a", encoding="utf-8") as f:
        for persona, channel, style in combos:
            if made >= args.n:
                break
            for attempt in range(4):
                try:
                    raw = client.complete("You write realistic sample messages for software testing.",
                                          PROMPT.format(persona=persona, channel=channel, style=style))
                    text = scrub(json.loads(raw[raw.find("{"): raw.rfind("}") + 1])["text"])
                    break
                except llm.LLMError as e:
                    wait = 20 if "429" in str(e) else 3
                    print(f"  retry in {wait}s ({e})")
                    time.sleep(wait)
                except (ValueError, KeyError, TypeError):
                    text = ""
                    break
            else:
                continue
            if not text or text in seen or len(text) > 6000:
                continue
            seen.add(text)
            made += 1
            f.write(json.dumps({"id": f"{args.prefix}-{n0 + made:03d}", "source": f"synthetic:{client.model}",
                                "persona": persona, "channel": channel, "style": style.split(",")[0],
                                "text": text, "labels": None}, ensure_ascii=False) + "\n")
            f.flush()
            print(f"  {n0 + made:3d}. {persona} / {channel}: {text[:70]!r}")
            time.sleep(1.5)  # stay under free-tier rate limits
    print(f"Added {made} synthetic request(s) to {out}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
