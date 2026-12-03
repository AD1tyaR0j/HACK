"""Pydantic models for extraction, verification, brief assembly, and API I/O."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

FieldKey = Literal[
    "project_type",
    "pages",
    "features",
    "deadline",
    "definition_of_done",
    "content_assets",
    "design_direction",
    "budget",
    "platform_tech",
    "hosting_domain",
    "revisions",
]

ItemStatus = Literal[
    "confirmed",
    "confirmed_out_of_scope",
    "unclear",
    "missing",
]

OverallFieldStatus = Literal["confirmed", "partial", "unclear", "missing"]
SourceKind = Literal["original", "reply"]
EngineKind = Literal["rules", "ai"]
ModeUsed = Literal["rules_only", "hybrid_ai", "rules_fallback"]


class PhraseSpan(BaseModel):
    """A phrase extracted from source text with exact character positions."""

    id: str
    text: str
    start: int
    end: int
    source: SourceKind = "original"


class VagueTermMatch(BaseModel):
    """A vague, hedged, or relative word/phrase underlined in source text."""

    id: str
    word: str
    start: int
    end: int
    category: Literal[
        "vague_style",
        "vague_timeline",
        "vague_scope",
        "hedge",
        "relative_date",
        "vague_budget",
    ]
    missing_decision: str
    field: FieldKey | None = None
    source: SourceKind = "original"


class ExtractedItem(BaseModel):
    """A single grounded or missing finding mapped to one of the 11 brief fields."""

    id: str
    field: FieldKey
    field_label: str
    status: ItemStatus
    value: str
    quote: str = ""
    start: int | None = None
    end: int | None = None
    highlight_start: int | None = None
    highlight_end: int | None = None
    source: SourceKind = "original"
    reason: str | None = None
    vague_terms: list[VagueTermMatch] = Field(default_factory=list)
    engine: EngineKind = "rules"
    verified_in_source: bool = True


class FieldSummary(BaseModel):
    """Aggregated status for one of the 11 fixed brief fields."""

    field: FieldKey
    field_label: str
    priority: int
    tier: str
    why_it_matters: str
    overall_status: OverallFieldStatus
    items: list[ExtractedItem] = Field(default_factory=list)


class BriefField(BaseModel):
    """One field row of the template-generated draft brief."""

    field: FieldKey
    field_label: str
    brief_label: str
    status: OverallFieldStatus
    display_value: str
    confirmed_values: list[str] = Field(default_factory=list)
    out_of_scope_values: list[str] = Field(default_factory=list)
    unclear_notes: list[str] = Field(default_factory=list)
    to_be_confirmed: bool = True


class ChecklistItem(BaseModel):
    """A tickable item in the Deliverables or Confirm-with-Client checklist."""

    id: str
    section: Literal["confirmed_scope", "confirm_with_client"]
    field: FieldKey
    text: str
    checked: bool = False
    quote: str | None = None


class ClientQuestion(BaseModel):
    """A prioritised client clarification question (max 7)."""

    id: str
    priority: int
    tier: str
    field: FieldKey
    field_label: str
    status: Literal["unclear", "missing", "partial"]
    question: str
    quote: str | None = None
    reason: str | None = None


class GroundingSummary(BaseModel):
    """Verification metrics proving zero ungrounded confirmed claims."""

    total_confirmed: int
    verified_confirmed: int
    total_unclear: int
    verified_unclear: int
    rejected_ungrounded: int
    percent_traced: float
    statement: str


class AnalyzeRequest(BaseModel):
    """Request payload for /api/analyze."""

    text: str = Field(..., min_length=1, max_length=25_000)
    use_ai: bool = False


class ReplyUpdateRequest(BaseModel):
    """Request payload for /api/reply-update."""

    original_text: str = Field(..., min_length=1, max_length=25_000)
    reply_text: str = Field(..., min_length=1, max_length=25_000)
    use_ai: bool = False


class AnalysisResponse(BaseModel):
    """Full structured output for a client request."""

    original_text: str
    phrases: list[PhraseSpan]
    vague_terms: list[VagueTermMatch]
    items: list[ExtractedItem]
    field_summaries: list[FieldSummary]
    brief_fields: list[BriefField]
    brief_text: str
    out_of_scope: list[str]
    checklist: list[ChecklistItem]
    questions: list[ClientQuestion]
    mode_used: ModeUsed
    ai_requested: bool
    ai_fallback_reason: str | None = None
    grounding: GroundingSummary


class ReplyFieldChange(BaseModel):
    """Before/after status transition for one field after pasting a client reply."""

    field: FieldKey
    field_label: str
    before_status: OverallFieldStatus
    after_status: OverallFieldStatus
    before_display: str
    after_display: str
    changed: bool
    new_quotes: list[str] = Field(default_factory=list)


class ReplyUpdateResponse(BaseModel):
    """Before/after comparison and updated brief after applying a client reply."""

    before: AnalysisResponse
    after: AnalysisResponse
    reply_text: str
    reply_phrases: list[PhraseSpan]
    reply_vague_terms: list[VagueTermMatch]
    field_changes: list[ReplyFieldChange]
    resolved_count: int
    still_open_count: int
