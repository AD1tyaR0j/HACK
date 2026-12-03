"""End-to-end BriefReady pipeline: single request analysis and client-reply update."""

from __future__ import annotations

from app.config import Settings, get_settings
from app.engine.brief_builder import (
    build_brief,
    build_checklist,
    build_field_summaries,
    build_questions,
)
from app.engine.llm_assist import extract_with_ai_optional, extract_with_ai_optional_sync
from app.engine.phrases import split_into_phrases
from app.engine.rules import detect_vague_terms, extract_with_rules
from app.engine.verifier import (
    add_computed_missing_items,
    build_grounding_summary,
    verify_and_merge_items,
)
from app.models import (
    AnalysisResponse,
    ExtractedItem,
    FieldKey,
    ModeUsed,
    PhraseSpan,
    ReplyFieldChange,
    ReplyUpdateResponse,
    SourceKind,
    VagueTermMatch,
)


def _finalize_source_extraction(
    *,
    text: str,
    phrases: list[PhraseSpan],
    vague_terms: list[VagueTermMatch],
    rules_items: list[ExtractedItem],
    ai_items: list[ExtractedItem],
    use_ai: bool,
    fallback_reason: str | None,
) -> tuple[
    list[PhraseSpan],
    list[VagueTermMatch],
    list[ExtractedItem],
    int,
    ModeUsed,
    str | None,
]:
    candidate_items = list(rules_items)
    mode_used: ModeUsed = "rules_only"
    if use_ai:
        if fallback_reason is None:
            candidate_items.extend(ai_items)
            mode_used = "hybrid_ai"
        else:
            mode_used = "rules_fallback"

    verified_items, rejected_ungrounded = verify_and_merge_items(
        source_text=text,
        candidate_items=candidate_items,
        vague_terms=vague_terms,
    )
    return phrases, vague_terms, verified_items, rejected_ungrounded, mode_used, fallback_reason


def _extract_verified_sync(
    text: str,
    source: SourceKind,
    use_ai: bool,
    settings: Settings,
) -> tuple[
    list[PhraseSpan],
    list[VagueTermMatch],
    list[ExtractedItem],
    int,
    ModeUsed,
    str | None,
]:
    phrases = split_into_phrases(text, source=source)
    vague_terms = detect_vague_terms(text, phrases, source=source)
    rules_items = extract_with_rules(text, phrases, vague_terms, source=source)
    ai_items: list[ExtractedItem] = []
    fallback_reason: str | None = None
    if use_ai:
        ai_items, fallback_reason = extract_with_ai_optional_sync(
            text, settings=settings, source=source
        )
    return _finalize_source_extraction(
        text=text,
        phrases=phrases,
        vague_terms=vague_terms,
        rules_items=rules_items,
        ai_items=ai_items,
        use_ai=use_ai,
        fallback_reason=fallback_reason,
    )


async def _extract_verified_for_source(
    text: str,
    source: SourceKind,
    use_ai: bool,
    settings: Settings,
) -> tuple[
    list[PhraseSpan],
    list[VagueTermMatch],
    list[ExtractedItem],
    int,
    ModeUsed,
    str | None,
]:
    """Run Steps 2-5 on a single text source (original request or client reply)."""
    phrases = split_into_phrases(text, source=source)
    vague_terms = detect_vague_terms(text, phrases, source=source)
    rules_items = extract_with_rules(text, phrases, vague_terms, source=source)
    ai_items: list[ExtractedItem] = []
    fallback_reason: str | None = None
    if use_ai:
        ai_items, fallback_reason = await extract_with_ai_optional(
            text, settings=settings, source=source
        )
    return _finalize_source_extraction(
        text=text,
        phrases=phrases,
        vague_terms=vague_terms,
        rules_items=rules_items,
        ai_items=ai_items,
        use_ai=use_ai,
        fallback_reason=fallback_reason,
    )


def _assemble_analysis_response(
    *,
    original_text: str,
    phrases: list[PhraseSpan],
    vague_terms: list[VagueTermMatch],
    verified_items: list[ExtractedItem],
    rejected_ungrounded: int,
    mode_used: ModeUsed,
    ai_requested: bool,
    ai_fallback_reason: str | None,
) -> AnalysisResponse:
    """Run Steps 5b-7 to assemble full response from verified items."""
    all_items = add_computed_missing_items(verified_items)
    field_summaries = build_field_summaries(all_items)
    brief_fields, brief_text, out_of_scope = build_brief(field_summaries)
    checklist = build_checklist(field_summaries)
    questions = build_questions(field_summaries)
    grounding = build_grounding_summary(all_items, rejected_ungrounded)

    return AnalysisResponse(
        original_text=original_text,
        phrases=phrases,
        vague_terms=vague_terms,
        items=all_items,
        field_summaries=field_summaries,
        brief_fields=brief_fields,
        brief_text=brief_text,
        out_of_scope=out_of_scope,
        checklist=checklist,
        questions=questions,
        mode_used=mode_used,
        ai_requested=ai_requested,
        ai_fallback_reason=ai_fallback_reason,
        grounding=grounding,
    )


def analyze_request_sync(
    text: str,
    use_ai: bool = False,
    settings: Settings | None = None,
) -> AnalysisResponse:
    """Synchronous execution of Steps 1-7 on a pasted client request."""
    cfg = settings or get_settings()
    (
        phrases,
        vague_terms,
        verified_items,
        rejected_ungrounded,
        mode_used,
        fallback_reason,
    ) = _extract_verified_sync(
        text=text,
        source="original",
        use_ai=use_ai,
        settings=cfg,
    )

    return _assemble_analysis_response(
        original_text=text,
        phrases=phrases,
        vague_terms=vague_terms,
        verified_items=verified_items,
        rejected_ungrounded=rejected_ungrounded,
        mode_used=mode_used,
        ai_requested=use_ai,
        ai_fallback_reason=fallback_reason,
    )


async def analyze_request(
    text: str,
    use_ai: bool = False,
    settings: Settings | None = None,
) -> AnalysisResponse:
    """Execute Steps 1-7 on a pasted client request."""
    cfg = settings or get_settings()
    (
        phrases,
        vague_terms,
        verified_items,
        rejected_ungrounded,
        mode_used,
        fallback_reason,
    ) = await _extract_verified_for_source(
        text=text,
        source="original",
        use_ai=use_ai,
        settings=cfg,
    )

    return _assemble_analysis_response(
        original_text=text,
        phrases=phrases,
        vague_terms=vague_terms,
        verified_items=verified_items,
        rejected_ungrounded=rejected_ungrounded,
        mode_used=mode_used,
        ai_requested=use_ai,
        ai_fallback_reason=fallback_reason,
    )


def _merge_original_and_reply_items(
    before_items: list[ExtractedItem],
    reply_items: list[ExtractedItem],
) -> list[ExtractedItem]:
    """Merge verified reply answers onto before items."""
    orig_evidence = [it for it in before_items if it.status != "missing"]
    reply_confirmed_fields: set[FieldKey] = {
        it.field for it in reply_items if it.status in ("confirmed", "confirmed_out_of_scope")
    }
    reply_unclear_fields: set[FieldKey] = {
        it.field for it in reply_items if it.status == "unclear"
    }

    merged: list[ExtractedItem] = []
    for item in orig_evidence:
        if item.status == "unclear" and (
            item.field in reply_confirmed_fields or item.field in reply_unclear_fields
        ):
            continue
        merged.append(item)

    for r_item in reply_items:
        is_dup = any(
            ex.field == r_item.field
            and ex.status == r_item.status
            and ex.value.strip().lower() == r_item.value.strip().lower()
            for ex in merged
        )
        if not is_dup:
            merged.append(r_item)

    return merged


def _build_reply_diff(
    *,
    before: AnalysisResponse,
    original_text: str,
    reply_text: str,
    reply_phrases: list[PhraseSpan],
    reply_vague_terms: list[VagueTermMatch],
    reply_verified: list[ExtractedItem],
    reply_rejected: int,
    reply_mode: ModeUsed,
    reply_fallback: str | None,
    use_ai: bool,
) -> ReplyUpdateResponse:
    merged_items = _merge_original_and_reply_items(before.items, reply_verified)
    after = _assemble_analysis_response(
        original_text=original_text,
        phrases=before.phrases,
        vague_terms=before.vague_terms,
        verified_items=merged_items,
        rejected_ungrounded=before.grounding.rejected_ungrounded + reply_rejected,
        mode_used=reply_mode if before.mode_used == "rules_only" else before.mode_used,
        ai_requested=use_ai,
        ai_fallback_reason=reply_fallback or before.ai_fallback_reason,
    )

    before_brief_map = {bf.field: bf for bf in before.brief_fields}
    after_brief_map = {bf.field: bf for bf in after.brief_fields}
    reply_quotes_by_field: dict[FieldKey, list[str]] = {}
    for rit in reply_verified:
        reply_quotes_by_field.setdefault(rit.field, []).append(rit.quote)

    field_changes: list[ReplyFieldChange] = []
    resolved_count = 0
    still_open_count = 0

    for summary in after.field_summaries:
        b_field = before_brief_map[summary.field]
        a_field = after_brief_map[summary.field]
        new_quotes = reply_quotes_by_field.get(summary.field, [])
        changed = (
            b_field.status != a_field.status
            or b_field.display_value != a_field.display_value
            or bool(new_quotes)
        )
        if b_field.status != "confirmed" and a_field.status == "confirmed":
            resolved_count += 1
        if a_field.status != "confirmed":
            still_open_count += 1

        field_changes.append(
            ReplyFieldChange(
                field=summary.field,
                field_label=summary.field_label,
                before_status=b_field.status,
                after_status=a_field.status,
                before_display=b_field.display_value,
                after_display=a_field.display_value,
                changed=changed,
                new_quotes=new_quotes,
            )
        )

    return ReplyUpdateResponse(
        before=before,
        after=after,
        reply_text=reply_text,
        reply_phrases=reply_phrases,
        reply_vague_terms=reply_vague_terms,
        field_changes=field_changes,
        resolved_count=resolved_count,
        still_open_count=still_open_count,
    )


def apply_client_reply_sync(
    original_text: str,
    reply_text: str,
    use_ai: bool = False,
    settings: Settings | None = None,
) -> ReplyUpdateResponse:
    """Synchronous client-reply update returning before/after diff."""
    cfg = settings or get_settings()
    before = analyze_request_sync(original_text, use_ai=use_ai, settings=cfg)
    (
        reply_phrases,
        reply_vague_terms,
        reply_verified,
        reply_rejected,
        reply_mode,
        reply_fallback,
    ) = _extract_verified_sync(
        text=reply_text,
        source="reply",
        use_ai=use_ai,
        settings=cfg,
    )
    return _build_reply_diff(
        before=before,
        original_text=original_text,
        reply_text=reply_text,
        reply_phrases=reply_phrases,
        reply_vague_terms=reply_vague_terms,
        reply_verified=reply_verified,
        reply_rejected=reply_rejected,
        reply_mode=reply_mode,
        reply_fallback=reply_fallback,
        use_ai=use_ai,
    )


async def apply_client_reply(
    original_text: str,
    reply_text: str,
    use_ai: bool = False,
    settings: Settings | None = None,
) -> ReplyUpdateResponse:
    """Update an analyzed request with a client reply and produce a before/after diff."""
    cfg = settings or get_settings()
    before = await analyze_request(original_text, use_ai=use_ai, settings=cfg)
    (
        reply_phrases,
        reply_vague_terms,
        reply_verified,
        reply_rejected,
        reply_mode,
        reply_fallback,
    ) = await _extract_verified_for_source(
        text=reply_text,
        source="reply",
        use_ai=use_ai,
        settings=cfg,
    )
    return _build_reply_diff(
        before=before,
        original_text=original_text,
        reply_text=reply_text,
        reply_phrases=reply_phrases,
        reply_vague_terms=reply_vague_terms,
        reply_verified=reply_verified,
        reply_rejected=reply_rejected,
        reply_mode=reply_mode,
        reply_fallback=reply_fallback,
        use_ai=use_ai,
    )
