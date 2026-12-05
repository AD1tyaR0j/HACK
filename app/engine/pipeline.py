"""End-to-end review and client-reply update."""
from __future__ import annotations

import difflib
import re
from functools import lru_cache

from . import compose, llm, rules
from .lexicon import SLOT_BY_KEY
from .models import Item, Question, Review, SlotChange, Status, UpdateResponse
from .rules import assess, is_question
from .text import Clause
from .verify import grounding, merge, verify_llm_items

REPLY_SEP = "\n\n--- Client reply ---\n"
SINGLE_VALUED = {"deadline", "budget", "revisions", "project_type"}
MULTI_VALUED = {"features", "pages", "platform"}


def _extract(text: str, use_llm: bool, client: llm.Completer | None) -> tuple[list[Item], list, list[str], str]:
    items, vague, warnings = rules.extract(text)
    mode = "rules"
    if use_llm:
        client = client or llm.from_env()
        if client is None:
            warnings.append("AI assist requested but no LLM is configured; showing rules-only result")
        else:
            try:
                raw = llm.extract(text, client)
            except llm.LLMError as e:
                warnings.append(f"AI assist failed ({e}); showing rules-only result")
                mode = "rules (AI fallback)"
            else:
                verified, w = verify_llm_items(text, raw)
                warnings += w
                items, added = merge(items, verified)
                mode = "rules+llm"
                if added:
                    warnings.append(f"AI assist added {added} verified item(s)")
    return items, vague, warnings, mode


def _finish(text: str, items: list[Item], vague, warnings: list[str], mode: str) -> Review:
    items = sorted(items, key=lambda i: (i.value_span.start if i.value_span else 10**9, i.slot))
    for n, it in enumerate(items, 1):
        it.id = f"i{n}"
    slots = compose.summaries(items)
    return Review(
        original=text,
        items=items,
        slots=slots,
        vague_terms=vague,
        questions=compose.questions(text, items),
        brief_markdown=compose.brief_markdown(text, items),
        checklist=compose.checklist(text, items),
        counts=compose.counts(slots, items),
        grounding=grounding(text, items),
        mode=mode,
        warnings=warnings,
    )


def review(text: str, use_llm: bool = False, client: llm.Completer | None = None) -> Review:
    if not use_llm:
        return _rules_review(text).model_copy(deep=True)  # callers may mutate; hand out a copy
    items, vague, warnings, mode = _extract(text, use_llm, client)
    return _finish(text, items, vague, warnings, mode)


@lru_cache(maxsize=256)
def _rules_review(text: str) -> Review:
    items, vague, warnings, mode = _extract(text, False, None)
    return _finish(text, items, vague, warnings, mode)


_NUMBERED = re.compile(r"^[ \t]*(\d{1,2})[.):\-][ \t]*(\S.*?)[ \t]*$", re.M)


def update(original: str, reply: str, questions: list[Question], use_llm: bool = False,
           client: llm.Completer | None = None) -> UpdateResponse:
    before = review(original, use_llm, client)
    combined = original + REPLY_SEP + reply
    offset = len(original) + len(REPLY_SEP)
    items, vague, warnings, mode = _extract(combined, use_llm, client)
    for it in items:
        if it.value_span and it.value_span.start >= offset:
            it.source = "reply"

    # Numbered answers ("1. Home, About, Contact") map to the question with that number.
    qs = questions or before.questions
    for m in _NUMBERED.finditer(reply):
        n = int(m.group(1))
        if not 1 <= n <= len(qs):
            continue
        slot = qs[n - 1].slot
        if slot not in SLOT_BY_KEY:
            continue
        a, b = offset + m.start(2), offset + m.end(2)
        # the rules already understood this line (possibly as another slot): trust them
        if any(i.value_span and a <= i.value_span.start < b for i in items):
            continue
        clause = Clause(combined[a:b], a, b)
        st, reason, excl = assess(clause, a, b, slot, asked=is_question(combined, clause))
        items.append(Item(
            slot=slot, slot_label=SLOT_BY_KEY[slot].label, value=combined[a:b], status=st,
            evidence={"quote": combined[a:b], "start": a, "end": b}, value_span={"start": a, "end": b},
            reason=f"Answer to question {n}" + ("" if st == Status.confirmed else f"; {reason}"),
            excluded=excl, source="reply",
        ))

    items = _supersede(items, offset)
    after = _finish(combined, items, vague, warnings, mode)

    changes = [SlotChange(slot=b.slot, label=b.label, before=b.status, after=a.status)
               for b, a in zip(before.slots, after.slots) if b.status != a.status]
    diff = list(difflib.unified_diff(before.brief_markdown.splitlines(), after.brief_markdown.splitlines(),
                                     "before", "after", n=0, lineterm=""))
    return UpdateResponse(before=before, after=after, changes=changes, brief_diff=diff)


def _supersede(items: list[Item], offset: int) -> list[Item]:
    """Newer (reply) statements replace older ones they answer."""
    reply = [i for i in items if i.source == "reply"]
    keep: list[Item] = []
    for it in items:
        if it.source == "reply":
            keep.append(it)
            continue
        same_slot = [r for r in reply if r.slot == it.slot]
        answered = [r for r in same_slot if r.status == Status.confirmed]
        drop = False
        if it.slot in MULTI_VALUED:
            drop = any(r.value.lower() == it.value.lower() for r in same_slot if r.status == Status.confirmed) or (
                it.slot == "pages" and it.status == Status.unclear and bool(answered))
        elif answered:
            drop = it.slot in SINGLE_VALUED or it.status == Status.unclear
        if not drop:
            keep.append(it)
    return keep
