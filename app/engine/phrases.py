"""Step 2: Split source text into phrases while preserving exact character offsets."""

from __future__ import annotations

import re

from app.models import PhraseSpan, SourceKind

# Abbreviations that should not break a sentence.
_PROTECTED_ABBREV_RE = re.compile(
    r"\b(?:e\.g|i\.e|vs|mr|mrs|ms|dr|inc|ltd|co)\.$",
    re.IGNORECASE,
)
_SOFT_ABBREV_RE = re.compile(r"\b(?:approx|etc)\.$", re.IGNORECASE)
_LIST_NUMBER_PREFIX_RE = re.compile(r"^\s*\d+$")

# Bullet prefixes like "- ", "* ", "• ", or "1) " at start of line.
_BULLET_PREFIX_RE = re.compile(r"^(?:[-*•]+|\d+[.)])\s+")


def _trim_span(text: str, start: int, end: int) -> tuple[int, int]:
    """Shrink [start, end] to exclude leading/trailing whitespace and bullet markers."""
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    if start < end:
        match = _BULLET_PREFIX_RE.match(text[start:end])
        if match:
            start += match.end()
            while start < end and text[start].isspace():
                start += 1
    return start, end


def split_into_phrases(text: str, source: SourceKind = "original") -> list[PhraseSpan]:
    """Split text into sentence/line phrases with exact character offsets.

    Every returned PhraseSpan guarantees ``text[p.start:p.end] == p.text``.
    """
    if not text:
        return []

    phrases: list[PhraseSpan] = []
    n = len(text)
    seg_start = 0
    idx = 0

    def emit(raw_start: int, raw_end: int) -> None:
        s, e = _trim_span(text, raw_start, raw_end)
        if e > s:
            phrases.append(
                PhraseSpan(
                    id=f"{source}_p{len(phrases) + 1}",
                    text=text[s:e],
                    start=s,
                    end=e,
                    source=source,
                )
            )

    while idx < n:
        ch = text[idx]

        # Always break on newlines or semicolons.
        if ch in ("\n", "\r", ";"):
            emit(seg_start, idx)
            idx += 1
            while idx < n and text[idx] in ("\n", "\r", ";"):
                idx += 1
            seg_start = idx
            continue

        # Break on . ! ? when followed by whitespace/end and not inside numbers/URLs/abbrevs.
        if ch in (".", "!", "?"):
            next_ch = text[idx + 1] if idx + 1 < n else ""
            prev_ch = text[idx - 1] if idx > 0 else ""

            if ch == ".":
                # Do not split numbered list markers like "1. Launch..."
                if _LIST_NUMBER_PREFIX_RE.match(text[seg_start:idx]):
                    idx += 1
                    continue
                # Keep decimals (e.g. 3.5), domain/tech tokens (stripe.com, next.js), and abbreviations.
                if prev_ch.isdigit() and next_ch.isdigit():
                    idx += 1
                    continue
                if next_ch and not next_ch.isspace() and next_ch not in ('"', "'", ")", "]"):
                    idx += 1
                    continue
                prefix_slice = text[max(seg_start, idx - 12) : idx + 1]
                if _PROTECTED_ABBREV_RE.search(prefix_slice):
                    idx += 1
                    continue
                if _SOFT_ABBREV_RE.search(prefix_slice):
                    # Only split after approx./etc. if followed by whitespace + uppercase letter.
                    rest = text[idx + 1 :].lstrip()
                    if not rest or not rest[0].isupper():
                        idx += 1
                        continue

            if not next_ch or next_ch.isspace() or next_ch in ('"', "'", ")", "]"):
                end_pos = idx + 1
                while end_pos < n and text[end_pos] in ('"', "'", ")", "]"):
                    end_pos += 1
                emit(seg_start, end_pos)
                idx = end_pos
                seg_start = idx
                continue

        idx += 1

    if seg_start < n:
        emit(seg_start, n)

    return phrases


def find_local_clause_bounds(phrase_text: str, rel_start: int, rel_end: int) -> tuple[int, int]:
    """Find the local sub-clause boundaries around [rel_start, rel_end] inside a phrase.

    Breaks at commas, em-dashes, 'but', 'except', 'without', or 'and' conjunctions
    when checking whether a hedge or negation applies specifically to that match.
    """
    delimiters = [",", "—", "–", " but ", " and ", " however ", " except ", " plus "]
    clause_start = 0
    clause_end = len(phrase_text)
    lowered = phrase_text.lower()

    for delim in delimiters:
        pos = lowered.rfind(delim, 0, rel_start)
        if pos != -1:
            candidate = pos + len(delim)
            if candidate > clause_start:
                clause_start = candidate

    for delim in delimiters:
        pos = lowered.find(delim, rel_end)
        if pos != -1 and pos < clause_end:
            clause_end = pos

    return clause_start, clause_end
