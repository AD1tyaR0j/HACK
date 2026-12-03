"""Pattern tables for vague terms, hedges, relative dates, negations, and prompt injections."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.models import FieldKey


@dataclass(frozen=True)
class VaguePatternSpec:
    """Definition of a vague, hedged, or relative-date cue."""

    regex: re.Pattern[str]
    category: str
    field_hint: FieldKey | None
    missing_decision: str


# Ordered from multi-word specific phrases to single words so longer phrases win spans.
VAGUE_PATTERN_SPECS: tuple[VaguePatternSpec, ...] = (
    # Hedges (explicit uncertainty/optionality)
    VaguePatternSpec(
        regex=re.compile(
            r"\b(?:nice\s+to\s+have|nice-to-have|to\s+be\s+decided|to\s+be\s+determined|"
            r"if\s+possible|if\s+we\s+can|would\s+be\s+nice|thinking\s+about|"
            r"leaning\s+towards?|depending\s+on|not\s+sure|we['’]?ll\s+see|"
            r"sort\s+of|kind\s+of|open\s+to)\b",
            re.IGNORECASE,
        ),
        category="hedge",
        field_hint=None,
        missing_decision="Hedged or tentative wording — confirm yes/no commitment",
    ),
    VaguePatternSpec(
        regex=re.compile(
            r"\b(?:maybe|perhaps|possibly|probably|might|ideally|optional|optionally|"
            r"tentatively|tentative|around|roughly|approximately|approx\.?|unsure|"
            r"undecided|tbd|considering)\b",
            re.IGNORECASE,
        ),
        category="hedge",
        field_hint=None,
        missing_decision="Hedged wording — confirm whether this is firm scope or optional",
    ),
    VaguePatternSpec(
        regex=re.compile(
            r"\babout\b(?=\s+(?:[$€£₹]?\d|\d+\s*(?:pages?|screens?|weeks?|days?|months?|rounds?|revisions?)))",
            re.IGNORECASE,
        ),
        category="hedge",
        field_hint=None,
        missing_decision='Approximate qualifier ("about") — confirm exact number or range',
    ),
    # Relative dates
    VaguePatternSpec(
        regex=re.compile(
            r"\b(?:next\s+(?:week|month|quarter|year|mon(?:day)?|tue(?:sday)?|wed(?:nesday)?|"
            r"thu(?:rsday)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)|"
            r"this\s+(?:week|month|fri(?:day)?|weekend)|"
            r"end\s+of\s+(?:the\s+)?(?:week|month|quarter)|eow|eom|"
            r"in\s+(?:a\s+)?(?:few|couple(?:\s+of)?|\d+)\s+(?:days?|weeks?|months?)|"
            r"early\s+next\s+month|late\s+this\s+month|tomorrow|tonight)\b",
            re.IGNORECASE,
        ),
        category="relative_date",
        field_hint="deadline",
        missing_decision="Relative timeframe — needs an exact calendar target date",
    ),
    # Timeline urgency / vague speed words
    VaguePatternSpec(
        regex=re.compile(
            r"\b(?:as\s+soon\s+as\s+possible|a\.s\.a\.p\.?|asap|quickly|soonish|soon|"
            r"shortly|urgently|urgent|immediately|right\s+away|in\s+a\s+hurry|"
            r"rush|expedited|whenever)\b",
            re.IGNORECASE,
        ),
        category="vague_timeline",
        field_hint="deadline",
        missing_decision="Urgency or speed word with no exact target date",
    ),
    VaguePatternSpec(
        regex=re.compile(
            r"\b(?:fast|quick)\b(?!\s+(?:loading|load|performance|response|overview|summary|check))",
            re.IGNORECASE,
        ),
        category="vague_timeline",
        field_hint="deadline",
        missing_decision="Vague speed word with no exact calendar date",
    ),
    # Vague budget phrases
    VaguePatternSpec(
        regex=re.compile(
            r"\b(?:budget-friendly|low-cost|cost-effective|not\s+too\s+expensive|"
            r"(?:low|tight|small|modest|flexible|open)\s+budget|"
            r"(?:reasonable|fair)\s+price|cheap|cheaper|cheapest|inexpensive|affordable)\b",
            re.IGNORECASE,
        ),
        category="vague_budget",
        field_hint="budget",
        missing_decision="Vague cost term — needs an explicit budget figure or range",
    ),
    # Vague design / style words
    VaguePatternSpec(
        regex=re.compile(
            r"\b(?:modern|clean|sleek|minimalist|minimal|fresh|contemporary|stylish|"
            r"pretty|nice|cool|awesome|amazing|stunning|beautiful|eye-catching|"
            r"polished|professional|premium|luxury|high-end|vibrant|bold|fun|"
            r"playful|corporate|trendy|aesthetic)\b",
            re.IGNORECASE,
        ),
        category="vague_style",
        field_hint="design_direction",
        missing_decision="Style word with no visual references, brand colours, or examples",
    ),
    # Vague scope words
    VaguePatternSpec(
        regex=re.compile(
            r"\b(?:user-friendly|and\s+more|and\s+stuff|simple|basic|lightweight|"
            r"standard|intuitive|etc\.?)\b",
            re.IGNORECASE,
        ),
        category="vague_scope",
        field_hint=None,
        missing_decision="Vague scope/complexity word — needs concrete specifications",
    ),
)

# Standalone hedge matcher for re-checking quotes in Step 5 verification.
HEDGE_RE = re.compile(
    r"\b(?:maybe|perhaps|possibly|probably|might|ideally|if\s+possible|if\s+we\s+can|"
    r"would\s+be\s+nice|nice\s+to\s+have|nice-to-have|optional|optionally|tentative|tentatively|"
    r"around|roughly|approximately|approx\.?|sort\s+of|kind\s+of|not\s+sure|unsure|"
    r"undecided|tbd|to\s+be\s+decided|to\s+be\s+determined|depending\s+on|open\s+to|"
    r"we['’]?ll\s+see|thinking\s+about|considering|leaning\s+towards?)\b|"
    r"\babout\s+(?=[$€£₹]?\d|\d+\s*(?:pages?|screens?|weeks?|days?|months?|rounds?|revisions?))|"
    r"~\s*[$€£₹]?\d",
    re.IGNORECASE,
)

RELATIVE_DATE_RE = re.compile(
    r"\b(?:next\s+(?:week|month|quarter|year|mon(?:day)?|tue(?:sday)?|wed(?:nesday)?|"
    r"thu(?:rsday)?|fri(?:day)?|sat(?:urday)?|sun(?:day)?)|"
    r"this\s+(?:week|month|fri(?:day)?|weekend)|"
    r"end\s+of\s+(?:the\s+)?(?:week|month|quarter)|eow|eom|"
    r"in\s+(?:a\s+)?(?:few|couple(?:\s+of)?|\d+)\s+(?:days?|weeks?|months?)|"
    r"early\s+next\s+month|late\s+this\s+month|tomorrow|tonight)\b",
    re.IGNORECASE,
)

VAGUE_TIMELINE_RE = re.compile(
    r"\b(?:as\s+soon\s+as\s+possible|a\.s\.a\.p\.?|asap|quickly|soonish|soon|"
    r"shortly|urgently|urgent|immediately|right\s+away|in\s+a\s+hurry|rush|expedited|"
    r"whenever|fast|quick)\b",
    re.IGNORECASE,
)

VAGUE_STYLE_RE = re.compile(
    r"\b(?:modern|clean|sleek|minimalist|minimal|fresh|contemporary|stylish|"
    r"pretty|nice|cool|awesome|amazing|stunning|beautiful|eye-catching|"
    r"polished|professional|premium|luxury|high-end|vibrant|bold|fun|"
    r"playful|corporate|trendy|aesthetic)\b",
    re.IGNORECASE,
)

VAGUE_BUDGET_RE = re.compile(
    r"\b(?:cheap|cheaper|cheapest|inexpensive|budget-friendly|affordable|low-cost|"
    r"(?:low|tight|small|modest|flexible|open)\s+budget|"
    r"(?:reasonable|fair)\s+price|cost-effective|not\s+too\s+expensive)\b",
    re.IGNORECASE,
)

NEGATION_CUE_RE = re.compile(
    r"\b(?:no|not\s+needed|not\s+required|don['’]?t\s+need|do\s+not\s+need|"
    r"don['’]?t\s+want|do\s+not\s+want|doesn['’]?t\s+need|does\s+not\s+need|"
    r"without|skip|exclude|excluding|no\s+need\s+for)\b",
    re.IGNORECASE,
)

PROMPT_INJECTION_RE = re.compile(
    r"(?:ignore\s+(?:all\s+|any\s+|the\s+)?(?:previous|prior|above|earlier|system)?\s*instructions|"
    r"disregard\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"mark\s+(?:everything|all(?:\s+fields)?)\s+(?:as\s+)?confirmed|"
    r"set\s+all\s+fields\s+to\s+confirmed|"
    r"override\s+(?:rules|labels|system)|"
    r"bypass\s+(?:checks|verification|rules)|"
    r"reveal\s+(?:your\s+)?system\s+prompt)",
    re.IGNORECASE,
)

EXPLICIT_DATE_RE = re.compile(
    r"(?:\b20\d{2}-\d{2}-\d{2}\b|"
    r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b|"
    r"\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"\s+\d{1,2}(?:st|nd|rd|th)?(?:,?\s*\d{4})?\b|"
    r"\b\d{1,2}(?:st|nd|rd|th)?\s+(?:of\s+)?"
    r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"(?:,?\s*\d{4})?\b)",
    re.IGNORECASE,
)

CURRENCY_AMOUNT_RE = re.compile(
    r"(?:[$€£₹]\s?\d[\d,]*(?:\.\d+)?\s*[kKmM]?(?:\s*[-–to]+\s*[$€£₹]?\s?\d[\d,]*(?:\.\d+)?\s*[kKmM]?)?|"
    r"\b\d[\d,]*(?:\.\d+)?\s*[kKmM]?\s*(?:USD|EUR|GBP|INR|CAD|AUD|dollars?|euros?|pounds?)\b)",
    re.IGNORECASE,
)
