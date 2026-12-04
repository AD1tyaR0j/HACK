"""Pydantic contracts shared by the engine and the API."""
from __future__ import annotations

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

MAX_CHARS = 20_000


class Status(str, Enum):
    confirmed = "confirmed"
    unclear = "unclear"
    missing = "missing"


class Span(BaseModel):
    start: int
    end: int


class Evidence(BaseModel):
    quote: str
    start: int
    end: int


class Item(BaseModel):
    id: str = ""
    slot: str
    slot_label: str = ""
    value: str
    status: Status
    evidence: Optional[Evidence] = None
    value_span: Optional[Span] = None
    reason: str = ""
    excluded: bool = False
    source: Literal["rules", "llm", "reply"] = "rules"


class VagueTerm(BaseModel):
    term: str
    start: int
    end: int
    slot: str
    why: str
    suggestion: str


class Question(BaseModel):
    slot: str
    text: str
    reason: str
    priority: int


class ChecklistItem(BaseModel):
    text: str
    kind: Literal["deliverable", "confirm", "exclusion"]


class SlotSummary(BaseModel):
    slot: str
    label: str
    status: Status
    priority: int


class Review(BaseModel):
    original: str
    items: list[Item]
    slots: list[SlotSummary]
    vague_terms: list[VagueTerm]
    questions: list[Question]
    brief_markdown: str
    checklist: list[ChecklistItem]
    counts: dict[str, int]
    grounding: dict[str, float | int]
    mode: str
    warnings: list[str] = Field(default_factory=list)


def _check_text(v: str) -> str:
    if not v or not v.strip():
        raise ValueError("text must not be empty")
    if len(v) > MAX_CHARS:
        raise ValueError(f"text must be at most {MAX_CHARS} characters")
    return v


class ReviewRequest(BaseModel):
    text: str = Field(..., max_length=MAX_CHARS)
    use_llm: bool = False

    @field_validator("text")
    @classmethod
    def _v(cls, v: str) -> str:
        return _check_text(v)


class UpdateRequest(BaseModel):
    original: str = Field(..., max_length=MAX_CHARS)
    reply: str = Field(..., max_length=MAX_CHARS)
    questions: list[Question] = Field(default_factory=list)
    use_llm: bool = False

    @field_validator("original", "reply")
    @classmethod
    def _v(cls, v: str) -> str:
        return _check_text(v)


class SlotChange(BaseModel):
    slot: str
    label: str
    before: Status
    after: Status


class UpdateResponse(BaseModel):
    before: Review
    after: Review
    changes: list[SlotChange]
    brief_diff: list[str]


class AgentStep(BaseModel):
    n: int
    tool: str
    args: dict[str, str] = Field(default_factory=dict)
    summary: str
    ms: float


class AgentResponse(BaseModel):
    goal: str
    steps: list[AgentStep]
    answer: str
    mode: str
    warnings: list[str] = Field(default_factory=list)
    review: Review


class AgentRequest(BaseModel):
    text: str = Field(..., max_length=MAX_CHARS)
    goal: str = Field("", max_length=500)
    reply: Optional[str] = Field(None, max_length=MAX_CHARS)
    questions: list[Question] = Field(default_factory=list)
    use_llm: bool = False

    @field_validator("text")
    @classmethod
    def _v(cls, v: str) -> str:
        return _check_text(v)
