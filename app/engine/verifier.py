"""Step 5: Deterministic quote verification, anti-injection re-labelling, and grounding stats."""

from __future__ import annotations

import re

from app.engine.fields import ALL_FIELD_KEYS, FIELD_MAP
from app.engine.patterns import (
    CURRENCY_AMOUNT_RE,
    EXPLICIT_DATE_RE,
    HEDGE_RE,
    NEGATION_CUE_RE,
    PROMPT_INJECTION_RE,
    RELATIVE_DATE_RE,
    VAGUE_BUDGET_RE,
    VAGUE_STYLE_RE,
    VAGUE_TIMELINE_RE,
)
from app.models import ExtractedItem, FieldKey, GroundingSummary, VagueTermMatch

_OUT_OF_SCOPE_PROOF_RE = re.compile(
    r"(?:not\s+(?:needed|required|wanted)|isn['’]?t\s+(?:needed|required)|out\s+of\s+scope)",
    re.IGNORECASE,
)
_CONCRETE_DESIGN_PROOF_RE = re.compile(
    r"(?:https?://\S+|\b[a-z0-9-]+\.(?:com|io|app|co|org|net|design|dev)\b|"
    r"\b(?:figma|wireframes?|mockups?|brand\s+guidelines|style\s+guide|design\s+system)\b|"
    r"#[0-9a-fA-F]{3,6}\b|\bbrand\s+colou?rs?\b|\b(?:dark|light)\s+theme\b)",
    re.IGNORECASE,
)


def _locate_verbatim_quote(source_text: str, item: ExtractedItem) -> tuple[int, int] | None:
    """Verify that item.quote exists word-for-word in source_text and return exact offsets."""
    quote = item.quote
    if not quote or not quote.strip():
        return None

    if (
        item.start is not None
        and item.end is not None
        and 0 <= item.start < item.end <= len(source_text)
        and source_text[item.start : item.end] == quote
    ):
        return item.start, item.end

    idx = source_text.find(quote)
    if idx != -1:
        return idx, idx + len(quote)

    return None


def _recheck_label_by_code(
    item: ExtractedItem,
    vague_terms: list[VagueTermMatch],
) -> ExtractedItem:
    """Re-verify status deterministically so neither AI errors nor prompt injections bypass rules."""
    quote = item.quote

    # Confirm out-of-scope claims actually contain negation proof.
    if item.status == "confirmed_out_of_scope":
        if not (NEGATION_CUE_RE.search(quote) or _OUT_OF_SCOPE_PROOF_RE.search(quote)):
            return item.model_copy(
                update={
                    "status": "unclear",
                    "reason": "Marked out of scope without explicit negation words in quote — verify with client",
                }
            )
        return item

    if item.status != "confirmed":
        return item

    # Check hedges on any confirmed quote.
    hedge_match = HEDGE_RE.search(quote)
    if hedge_match:
        return item.model_copy(
            update={
                "status": "unclear",
                "reason": f'Hedged with "{hedge_match.group(0)}" — confirm firm commitment',
            }
        )

    # Field-specific deterministic checks.
    if item.field == "deadline":
        if RELATIVE_DATE_RE.search(quote) or VAGUE_TIMELINE_RE.search(quote) or not EXPLICIT_DATE_RE.search(quote):
            return item.model_copy(
                update={
                    "status": "unclear",
                    "reason": "No exact calendar date found in quote — confirm target launch date",
                }
            )

    if item.field == "budget":
        if VAGUE_BUDGET_RE.search(quote) and not CURRENCY_AMOUNT_RE.search(quote):
            return item.model_copy(
                update={
                    "status": "unclear",
                    "reason": "Vague budget phrasing — confirm an exact dollar/currency range",
                }
            )
        if not (CURRENCY_AMOUNT_RE.search(quote) or re.search(r"\d", quote)):
            return item.model_copy(
                update={
                    "status": "unclear",
                    "reason": "No numeric budget figure present in quote",
                }
            )

    if item.field == "design_direction":
        if VAGUE_STYLE_RE.search(quote) and not _CONCRETE_DESIGN_PROOF_RE.search(quote):
            return item.model_copy(
                update={
                    "status": "unclear",
                    "reason": "Style word with no concrete visual references, brand colours, or design files",
                }
            )

    if item.field == "pages":
        if re.search(r"\b(?:a\s+few|several|etc\.?)\b", quote, re.I):
            return item.model_copy(
                update={
                    "status": "unclear",
                    "reason": "Open-ended or vague page count — confirm complete page list",
                }
            )

    # Ensure overlapping vague terms matching the same field downgrade confirmed AI claims.
    if item.engine == "ai" and item.start is not None and item.end is not None:
        for vt in vague_terms:
            if vt.start < item.end and item.start < vt.end:
                if vt.category == "hedge" or vt.field == item.field:
                    return item.model_copy(
                        update={
                            "status": "unclear",
                            "reason": f'Contains vague/hedged term "{vt.word}": {vt.missing_decision.lower()}',
                        }
                    )

    return item


def _spans_overlap(a: ExtractedItem, b: ExtractedItem) -> bool:
    if a.start is None or a.end is None or b.start is None or b.end is None:
        return False
    return a.start < b.end and b.start < a.end


def verify_and_merge_items(
    source_text: str,
    candidate_items: list[ExtractedItem],
    vague_terms: list[VagueTermMatch],
) -> tuple[list[ExtractedItem], int]:
    """Run Step 5 quote check and deterministic re-labelling across all items.

    Returns (verified_items, rejected_ungrounded_count).
    """
    verified: list[ExtractedItem] = []
    rejected_count = 0

    # Process rules items first so deterministic extractions take precedence over overlapping AI items.
    ordered = sorted(candidate_items, key=lambda it: (0 if it.engine == "rules" else 1, it.start or 0))

    for raw_item in ordered:
        if raw_item.field not in FIELD_MAP:
            rejected_count += 1
            continue
        if raw_item.status == "missing":
            continue
        if PROMPT_INJECTION_RE.search(raw_item.quote):
            rejected_count += 1
            continue

        located = _locate_verbatim_quote(source_text, raw_item)
        if located is None:
            rejected_count += 1
            continue

        start, end = located
        hl_s = raw_item.highlight_start
        hl_e = raw_item.highlight_end
        if hl_s is None or hl_e is None or hl_s < start or hl_e > end or hl_s >= hl_e:
            hl_s, hl_e = start, end

        item = raw_item.model_copy(
            update={
                "start": start,
                "end": end,
                "highlight_start": hl_s,
                "highlight_end": hl_e,
                "field_label": FIELD_MAP[raw_item.field].label,
                "verified_in_source": True,
            }
        )
        item = _recheck_label_by_code(item, vague_terms)

        # Deduplicate same-field duplicates / overlapping spans.
        is_duplicate = False
        for existing in verified:
            if existing.field != item.field or existing.source != item.source:
                continue
            same_norm_value = existing.value.strip().lower() == item.value.strip().lower()
            if same_norm_value and existing.status == item.status:
                is_duplicate = True
                break
            if item.engine == "ai" and _spans_overlap(existing, item):
                is_duplicate = True
                break
        if is_duplicate:
            continue

        verified.append(item)

    return verified, rejected_count


def add_computed_missing_items(items: list[ExtractedItem]) -> list[ExtractedItem]:
    """Step 4/5: Compute Missing status strictly for any of the 11 fields with zero evidence."""
    present_fields: set[FieldKey] = {
        it.field for it in items if it.status in ("confirmed", "confirmed_out_of_scope", "unclear")
    }
    all_items = list(items)
    for field_key in ALL_FIELD_KEYS:
        if field_key not in present_fields:
            spec = FIELD_MAP[field_key]
            all_items.append(
                ExtractedItem(
                    id=f"missing_{field_key}",
                    field=field_key,
                    field_label=spec.label,
                    status="missing",
                    value="",
                    quote="",
                    start=None,
                    end=None,
                    highlight_start=None,
                    highlight_end=None,
                    source="original",
                    reason=spec.why_it_matters,
                    vague_terms=[],
                    engine="rules",
                    verified_in_source=True,
                )
            )
    return all_items


def build_grounding_summary(
    items: list[ExtractedItem],
    rejected_ungrounded: int,
) -> GroundingSummary:
    """Compute grounding verification metrics for the UI grounding indicator."""
    confirmed = [it for it in items if it.status in ("confirmed", "confirmed_out_of_scope")]
    unclear = [it for it in items if it.status == "unclear"]

    verified_confirmed = sum(1 for it in confirmed if it.verified_in_source and bool(it.quote))
    verified_unclear = sum(1 for it in unclear if it.verified_in_source and bool(it.quote))
    total_confirmed = len(confirmed)
    percent = 100.0 if total_confirmed == 0 else round((verified_confirmed / total_confirmed) * 100.0, 1)

    if total_confirmed > 0:
        statement = (
            f"{int(percent) if percent == int(percent) else percent}% of confirmed items "
            "traced to the client's words."
        )
    else:
        statement = "100% grounded — 0 confirmed claims made without client quotes."

    return GroundingSummary(
        total_confirmed=total_confirmed,
        verified_confirmed=verified_confirmed,
        total_unclear=len(unclear),
        verified_unclear=verified_unclear,
        rejected_ungrounded=rejected_ungrounded,
        percent_traced=percent,
        statement=statement,
    )
