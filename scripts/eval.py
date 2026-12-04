"""Golden-set evaluation. Usage: python scripts/eval.py [--verbose] [--json out.json] [--strict]

--strict exits with status 1 if any metric misses its target (used by CI).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.engine.evaluate import DATASETS, TARGETS, run_eval  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--json")
    ap.add_argument("--strict", action="store_true")
    ap.add_argument("--set", choices=sorted(DATASETS), default="dev", help="dev (default) or real")
    args = ap.parse_args()
    path = DATASETS[args.set][0]
    if not path.exists():
        print(f"No {args.set} set yet ({path}). Import requests with scripts/import_requests.py.")
        return 0 if args.set == "real" else 1
    res = run_eval(path)
    m, ok = res["metrics"], res["passed"]
    print(f"{args.set} set: {res['requests']} labelled requests ({res['unlabelled']} unlabelled skipped), {res['labels']} slot labels\n")
    print("| Metric | Result | Target |\n|---|---|---|")
    for k in ("grounding_rate", "invented_facts", "slot_accuracy", "missing_recall", "confirmed_precision"):
        v, t = m[k], TARGETS[k]
        shown = str(v) if k == "invented_facts" else f"{v:.1%}"
        tshown = str(t) if k == "invented_facts" else f">= {t:.0%}"
        print(f"| {k} | {shown} {'PASS' if ok[k] else 'FAIL'} | {tshown} |")
    if args.verbose and res["errors"]:
        print("\nDisagreements:")
        for e in res["errors"]:
            print(f"{e['id']:16} {e['slot']:12} gold={e['gold']:9} pred={e['pred']}")
    if args.json:
        Path(args.json).write_text(json.dumps(res, indent=2))
    return 1 if args.strict and not all(ok.values()) else 0


if __name__ == "__main__":
    raise SystemExit(main())
