"""Steps 6 & 7: Template brief, checklist, and max-7 prioritised client questions."""

from __future__ import annotations

from app.engine.fields import FIELD_MAP, FIELD_SPECS, MAX_QUESTIONS
from app.models import (
    BriefField,
    ChecklistItem,
    ClientQuestion,
    ExtractedItem,
    FieldKey,
    FieldSummary,
    OverallFieldStatus,
)


def _dedupe_preserve_order(values: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for val in values:
        key = val.strip().lower()
        if key and key not in seen:
            seen.add(key)
            result.append(val.strip())
    return result


def build_field_summaries(items: list[ExtractedItem]) -> list[FieldSummary]:
    """Group all verified + missing items into the 11 canonical FieldSummary rows."""
    by_field: dict[FieldKey, list[ExtractedItem]] = {spec.key: [] for spec in FIELD_SPECS}
    for item in items:
        by_field[item.field].append(item)

    summaries: list[FieldSummary] = []
    for spec in FIELD_SPECS:
        field_items = by_field[spec.key]
        has_confirmed = any(
            it.status in ("confirmed", "confirmed_out_of_scope") for it in field_items
        )
        has_unclear = any(it.status == "unclear" for it in field_items)

        overall: OverallFieldStatus
        if has_confirmed and has_unclear:
            overall = "partial"
        elif has_confirmed:
            overall = "confirmed"
        elif has_unclear:
            overall = "unclear"
        else:
            overall = "missing"

        summaries.append(
            FieldSummary(
                field=spec.key,
                field_label=spec.label,
                priority=spec.priority,
                tier=spec.tier,
                why_it_matters=spec.why_it_matters,
                overall_status=overall,
                items=field_items,
            )
        )
    return summaries


def _unclear_brief_note(item: ExtractedItem) -> str:
    quote = item.quote.strip()
    if item.field == "deadline":
        return f'"{quote}" needs a date'
    if item.field == "design_direction":
        return f'"{quote}" needs references'
    if item.field == "budget":
        return f'"{quote}" needs firm range'
    if item.reason:
        return f'"{quote}" — {item.reason}'
    return f'"{quote}" needs confirmation'


def build_brief(field_summaries: list[FieldSummary]) -> tuple[list[BriefField], str, list[str]]:
    """Step 6: Assemble the draft brief strictly from template + verified Confirmed items."""
    brief_fields: list[BriefField] = []
    all_out_of_scope: list[str] = []

    for summary in field_summaries:
        spec = FIELD_MAP[summary.field]
        confirmed_vals = _dedupe_preserve_order(
            [it.value for it in summary.items if it.status == "confirmed"]
        )
        out_of_scope_vals = _dedupe_preserve_order(
            [it.value for it in summary.items if it.status == "confirmed_out_of_scope"]
        )
        all_out_of_scope.extend(out_of_scope_vals)

        unclear_items = [it for it in summary.items if it.status == "unclear"]
        unclear_notes = _dedupe_preserve_order([_unclear_brief_note(it) for it in unclear_items])

        parts: list[str] = []
        if confirmed_vals:
            parts.append(", ".join(confirmed_vals))
        if out_of_scope_vals:
            parts.append(f"Out of scope: {', '.join(out_of_scope_vals)}")

        if parts and not unclear_notes:
            display_value = "; ".join(parts)
            to_be_confirmed = False
        elif parts and unclear_notes:
            display_value = f"{'; '.join(parts)} (To be confirmed: {'; '.join(unclear_notes)})"
            to_be_confirmed = True
        elif unclear_notes:
            display_value = f"To be confirmed ({'; '.join(unclear_notes)})"
            to_be_confirmed = True
        else:
            display_value = "To be confirmed"
            to_be_confirmed = True

        brief_fields.append(
            BriefField(
                field=summary.field,
                field_label=spec.label,
                brief_label=spec.brief_label,
                status=summary.overall_status,
                display_value=display_value,
                confirmed_values=confirmed_vals,
                out_of_scope_values=out_of_scope_vals,
                unclear_notes=unclear_notes,
                to_be_confirmed=to_be_confirmed,
            )
        )

    lines = [f"{bf.brief_label}: {bf.display_value}" for bf in brief_fields]
    out_of_scope_unique = _dedupe_preserve_order(all_out_of_scope)
    if out_of_scope_unique:
        lines.append("")
        lines.append("Confirmed exclusions (out of scope):")
        for ex in out_of_scope_unique:
            lines.append(f"- {ex}")

    return brief_fields, "\n".join(lines), out_of_scope_unique


def build_checklist(field_summaries: list[FieldSummary]) -> list[ChecklistItem]:
    """Step 6b: Build tickable deliverables from Confirmed items and open client-confirmation items."""
    checklist: list[ChecklistItem] = []

    for summary in field_summaries:
        spec = FIELD_MAP[summary.field]
        for idx, item in enumerate(summary.items, start=1):
            if item.status == "confirmed":
                checklist.append(
                    ChecklistItem(
                        id=f"chk_c_{summary.field}_{idx}",
                        section="confirmed_scope",
                        field=summary.field,
                        text=f"{spec.brief_label}: {item.value}",
                        checked=False,
                        quote=item.quote,
                    )
                )
            elif item.status == "confirmed_out_of_scope":
                checklist.append(
                    ChecklistItem(
                        id=f"chk_oos_{summary.field}_{idx}",
                        section="confirmed_scope",
                        field=summary.field,
                        text=f"Confirm exclusion — {item.value}",
                        checked=True,
                        quote=item.quote,
                    )
                )

    for summary in field_summaries:
        if summary.overall_status == "confirmed":
            continue
        spec = FIELD_MAP[summary.field]
        unclear_items = [it for it in summary.items if it.status == "unclear"]
        if unclear_items:
            first_u = unclear_items[0]
            checklist.append(
                ChecklistItem(
                    id=f"chk_u_{summary.field}",
                    section="confirm_with_client",
                    field=summary.field,
                    text=f'{spec.checklist_confirm_text} (clarify "{first_u.quote}")',
                    checked=False,
                    quote=first_u.quote,
                )
            )
        else:
            checklist.append(
                ChecklistItem(
                    id=f"chk_m_{summary.field}",
                    section="confirm_with_client",
                    field=summary.field,
                    text=spec.checklist_confirm_text,
                    checked=False,
                    quote=None,
                )
            )

    return checklist


def build_questions(field_summaries: list[FieldSummary]) -> list[ClientQuestion]:
    """Step 7: Generate at most 7 prioritised client questions ordered by scope -> deadline -> content -> nice-to-haves."""
    questions: list[ClientQuestion] = []

    for summary in field_summaries:
        if summary.overall_status == "confirmed":
            continue
        if len(questions) >= MAX_QUESTIONS:
            break

        spec = FIELD_MAP[summary.field]
        unclear_items = [it for it in summary.items if it.status == "unclear"]

        if unclear_items:
            first_u = unclear_items[0]
            if summary.overall_status == "partial" and summary.field in ("pages", "features"):
                question_text = (
                    f'You mentioned "{first_u.quote}" — should we include that in scope or leave it out for now?'
                )
            elif summary.field in ("deadline", "design_direction"):
                question_text = f'{spec.unclear_question_prefix} You mentioned "{first_u.quote}".'
            else:
                question_text = f'{spec.unclear_question_prefix} You mentioned "{first_u.quote}".'

            questions.append(
                ClientQuestion(
                    id=f"q_{summary.field}",
                    priority=len(questions) + 1,
                    tier=spec.tier,
                    field=summary.field,
                    field_label=spec.label,
                    status="partial" if summary.overall_status == "partial" else "unclear",
                    question=question_text,
                    quote=first_u.quote,
                    reason=first_u.reason,
                )
            )
        else:
            questions.append(
                ClientQuestion(
                    id=f"q_{summary.field}",
                    priority=len(questions) + 1,
                    tier=spec.tier,
                    field=summary.field,
                    field_label=spec.label,
                    status="missing",
                    question=spec.missing_question,
                    quote=None,
                    reason=spec.why_it_matters,
                )
            )

    return questions
