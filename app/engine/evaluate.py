"""Golden-set evaluation shared by scripts/eval.py, the /api/eval endpoint and CI."""
from __future__ import annotations

import json
import re
from pathlib import Path

from .lexicon import SLOTS
from .pipeline import review
from .text import find_quote

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "evals" / "golden.jsonl"
DATASETS = {
    "dev": (GOLDEN, "Development set: written by the team while tuning the rules"),
    "real": (ROOT / "evals" / "real.jsonl", "Real set: anonymised client requests, never used for tuning"),
    "synthetic": (ROOT / "evals" / "synthetic.jsonl",
                  "Synthetic set 1: AI-written requests (disclosed); used to find and fix errors in v0.9"),
    "fresh": (ROOT / "evals" / "fresh.jsonl",
              "Synthetic set 2: 20 new AI-written requests generated after the fixes; never used for tuning"),
    "hinglish_tune": (ROOT / "evals" / "hinglish_tune.jsonl",
                      "Hinglish set A: 15 AI-written Hinglish requests; used to build the Hinglish word lists"),
    "hinglish": (ROOT / "evals" / "hinglish.jsonl",
                 "Hinglish set B: 15 AI-written Hinglish requests; held out, never used for tuning"),
}


def available() -> list[dict]:
    out = []
    for name, (path, desc) in DATASETS.items():
        if path.exists():
            rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
            out.append({"name": name, "description": desc, "requests": len(rows),
                        "labelled": sum(1 for r in rows if r.get("labels") is not None)})
    return out
TARGETS = {"slot_accuracy": 0.85, "missing_recall": 0.90, "confirmed_precision": 0.90,
           "grounding_rate": 1.0, "invented_facts": 0}
STATUSES = ("confirmed", "unclear", "missing")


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


def passes(name: str, value: float) -> bool:
    t = TARGETS[name]
    return value <= t if name == "invented_facts" else value >= t


def run_eval(path: Path = GOLDEN) -> dict:
    all_rows = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    rows = [r for r in all_rows if r.get("labels") is not None]  # unlabelled imports are skipped
    if not rows:
        raise ValueError(f"no labelled requests in {path.name}")
    total = correct = miss_gold = miss_hit = conf_pred = conf_ok = checked = grounded = invented = 0
    per_slot = {s.key: [0, 0] for s in SLOTS}
    confusion = {g: {p: 0 for p in STATUSES} for g in STATUSES}
    per_request, errors = [], []
    for row in rows:
        r = review(row["text"])
        pred = {s.slot: s.status.value for s in r.slots}
        ok_here = 0
        for s in SLOTS:
            g, p = row["labels"].get(s.key, "missing"), pred[s.key]
            total += 1
            hit = g == p
            correct += hit; ok_here += hit
            per_slot[s.key][0] += hit; per_slot[s.key][1] += 1
            confusion[g][p] += 1
            if g == "missing":
                miss_gold += 1; miss_hit += p == "missing"
            if p == "confirmed":
                conf_pred += 1; conf_ok += g == "confirmed"
            if not hit:
                errors.append({"id": row["id"], "slot": s.key, "gold": g, "pred": p})
        checked += r.grounding["checked"]; grounded += r.grounding["grounded"]
        for v in brief_values(r.brief_markdown):
            if find_quote(row["text"], v) is None:
                invented += 1
                errors.append({"id": row["id"], "slot": "brief", "gold": "-", "pred": f"invented: {v}"})
        per_request.append({"id": row["id"], "correct": ok_here, "of": len(SLOTS)})
    metrics = {
        "slot_accuracy": correct / total,
        "missing_recall": miss_hit / miss_gold if miss_gold else 1.0,
        "confirmed_precision": conf_ok / conf_pred if conf_pred else 1.0,
        "grounding_rate": grounded / checked if checked else 1.0,
        "invented_facts": invented,
    }
    labels = {s.key: s.label for s in SLOTS}
    return {
        "requests": len(rows), "unlabelled": len(all_rows) - len(rows), "labels": total, "metrics": metrics, "targets": TARGETS,
        "passed": {k: passes(k, v) for k, v in metrics.items()},
        "per_slot": [{"slot": k, "label": labels[k], "accuracy": c / n} for k, (c, n) in per_slot.items()],
        "confusion": confusion, "per_request": per_request, "errors": errors,
    }
