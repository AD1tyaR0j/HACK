"""Golden-set evaluation. Usage: python scripts/eval.py [--verbose] [--json out.json]"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.engine.lexicon import SLOTS  # noqa: E402
from app.engine.pipeline import review  # noqa: E402
from app.engine.text import find_quote  # noqa: E402

TARGETS = {"slot_accuracy": 0.85, "missing_recall": 0.90, "confirmed_precision": 0.90,
           "grounding_rate": 1.0, "invented_facts": 0}


def brief_values(md: str) -> list[str]:
    vals = []
    for line in md.splitlines():
        m = re.match(r"- \*\*.+?:\*\* (.+)$", line) or re.match(r"- (.+)$", line)
        if not m:
            continue
        v = m.group(1)
        if v.startswith("To be confirmed") or v == "None requested":
            continue
        v = re.sub(r" \(to confirm: .*\)$", "", v)
        vals += [p.strip() for p in v.split("; ") if p.strip()]
    return vals


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--json")
    args = ap.parse_args()

    rows = [json.loads(l) for l in (ROOT / "evals/golden.jsonl").read_text().splitlines() if l.strip()]
    total = correct = 0
    miss_gold = miss_hit = 0
    conf_pred = conf_ok = 0
    checked = grounded = invented = 0
    errors = []
    for row in rows:
        r = review(row["text"])
        pred = {s.slot: s.status.value for s in r.slots}
        for s in SLOTS:
            g = row["labels"].get(s.key, "missing")
            p = pred[s.key]
            total += 1
            correct += g == p
            if g == "missing":
                miss_gold += 1
                miss_hit += p == "missing"
            if p == "confirmed":
                conf_pred += 1
                conf_ok += g == "confirmed"
            if g != p:
                errors.append(f"{row['id']:16} {s.key:12} gold={g:9} pred={p}")
        checked += r.grounding["checked"]
        grounded += r.grounding["grounded"]
        for v in brief_values(r.brief_markdown):
            if find_quote(row["text"], v) is None:
                invented += 1
                errors.append(f"{row['id']:16} INVENTED brief value: {v!r}")

    m = {
        "requests": len(rows),
        "slot_accuracy": correct / total,
        "missing_recall": miss_hit / miss_gold if miss_gold else 1.0,
        "confirmed_precision": conf_ok / conf_pred if conf_pred else 1.0,
        "grounding_rate": grounded / checked if checked else 1.0,
        "invented_facts": invented,
    }
    print(f"Golden set: {m['requests']} requests, {total} slot labels\n")
    print("| Metric | Result | Target |\n|---|---|---|")
    for k in ("grounding_rate", "invented_facts", "slot_accuracy", "missing_recall", "confirmed_precision"):
        v, t = m[k], TARGETS[k]
        ok = v <= t if k == "invented_facts" else v >= t
        shown = str(v) if k == "invented_facts" else f"{v:.1%}"
        tshown = str(t) if k == "invented_facts" else f">= {t:.0%}"
        print(f"| {k} | {shown} {'PASS' if ok else 'FAIL'} | {tshown} |")
    if args.verbose and errors:
        print("\nDisagreements:")
        print("\n".join(errors))
    if args.json:
        Path(args.json).write_text(json.dumps({"metrics": m, "errors": errors}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
