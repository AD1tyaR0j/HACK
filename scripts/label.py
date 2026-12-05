"""Hand-label unlabelled requests in evals/real.jsonl, one field at a time.

Usage: python scripts/label.py [--set real|synthetic] [--labeller NAME]

For each field type c (confirmed), u (unclear) or Enter (missing). The engine's own prediction is NOT
shown, so it can't bias the label. Progress is saved after every request; quit any time with q.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.engine.lexicon import SLOTS  # noqa: E402

SETS = {"hinglish": ROOT / "evals" / "hinglish.jsonl", "hinglish_tune": ROOT / "evals" / "hinglish_tune.jsonl",
        "real": ROOT / "evals" / "real.jsonl", "synthetic": ROOT / "evals" / "synthetic.jsonl",
        "fresh": ROOT / "evals" / "fresh.jsonl"}
KEYS = {"c": "confirmed", "u": "unclear", "": "missing", "m": "missing"}
HELP = ("confirmed = stated explicitly, no hedge | unclear = mentioned but hedged, vague, relative or asked "
        "| missing = not mentioned at all")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--labeller", default="")
    ap.add_argument("--set", choices=sorted(SETS), default="real")
    args = ap.parse_args()
    REAL = SETS[args.set]
    if not REAL.exists():
        print(f"No {REAL.name} yet: run scripts/import_requests.py or scripts/generate_synthetic.py first.")
        return 1
    rows = [json.loads(l) for l in REAL.read_text().splitlines() if l.strip()]
    todo = [r for r in rows if r.get("labels") is None]
    print(f"{len(todo)} unlabelled of {len(rows)}. {HELP}\n")
    for r in todo:
        print("=" * 72 + f"\n{r['id']}\n" + "-" * 72 + f"\n{r['text']}\n" + "-" * 72)
        labels = {}
        for s in SLOTS:
            while True:
                a = input(f"  {s.label:32} [c/u/Enter=missing, q=quit]: ").strip().lower()
                if a == "q":
                    REAL.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows))
                    print("Saved. Bye.")
                    return 0
                if a in KEYS:
                    break
            if KEYS[a] != "missing":
                labels[s.key] = KEYS[a]
        r["labels"] = labels
        if args.labeller:
            r["labelled_by"] = args.labeller
        REAL.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows))
        print("  saved.\n")
    print(f"All labelled. Run: python scripts/eval.py --set {args.set} --verbose")
    return 0


if __name__ == "__main__":
    sys.exit(main())
