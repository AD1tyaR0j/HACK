"""Step 3 & 4: Deterministic rules engine for extracting all 11 fields, negations, and vague terms."""

from __future__ import annotations

import re

from app.engine.fields import FIELD_MAP
from app.engine.patterns import (
    CURRENCY_AMOUNT_RE,
    EXPLICIT_DATE_RE,
    HEDGE_RE,
    NEGATION_CUE_RE,
    PROMPT_INJECTION_RE,
    VAGUE_PATTERN_SPECS,
)
from app.engine.phrases import find_local_clause_bounds
from app.models import ExtractedItem, FieldKey, PhraseSpan, SourceKind, VagueTermMatch

# --- Project Type ---
_PROJECT_TYPE_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b(?:e-?commerce|online)\s+(?:store|shop|website|site)\b", re.I), "E-commerce store"),
    (re.compile(r"\b(?:shopify|woocommerce)\s+(?:store|shop|website|site)\b", re.I), "E-commerce store"),
    (re.compile(r"\bwebshop\b", re.I), "E-commerce store"),
    (re.compile(r"\b(?:mobile|ios|android)\s+app(?:lication)?\b", re.I), "Mobile app"),
    (re.compile(r"\b(?:web\s+app(?:lication)?|saas\s+app(?:lication)?|webapp)\b", re.I), "Web application"),
    (re.compile(r"\b(?:landing\s+page|one-page\s+(?:website|site)|single-page\s+(?:website|site))\b", re.I), "Landing page"),
    (re.compile(r"\b(?:website|site)\s+redesign\b", re.I), "Website redesign"),
    (re.compile(r"\bportfolio\s+(?:website|site)\b", re.I), "Portfolio website"),
    (re.compile(r"\b(?:client|member|customer)\s+portal\b", re.I), "Client portal"),
    (re.compile(r"\b(?:admin\s+panel|dashboard)\b", re.I), "Dashboard"),
    (re.compile(r"\bmarketplace\b", re.I), "Marketplace"),
    (re.compile(r"(?<!\.)\b(?:website|web\s+site|webpage|site)\b", re.I), "Website"),
    (re.compile(r"(?<!\.)\b(?:app|application)\b", re.I), "Application"),
)
_REF_SITE_PREFIX_RE = re.compile(
    r"(?:reference|example|like|other|similar|competitor|favorite|favourite|such as)\s+$",
    re.IGNORECASE,
)

# --- Pages ---
_PAGES_HEADER_LIST_RE = re.compile(
    r"\b(?:pages?|screens?|sections?|views?|tabs?)\s*(?::|are|include|including|like|such\s+as|-)\s*([^.;\n]+)",
    re.IGNORECASE,
)
_KNOWN_PAGE_NAMES = (
    "Home(?:page)?",
    "About(?:\\s+Us)?",
    "Contact(?:\\s+Us)?",
    "Services",
    "Pricing",
    "Menu",
    "Order\\s+Online",
    "Shop",
    "Store",
    "Products?",
    "Product\\s+Detail",
    "Cart",
    "Checkout",
    "FAQ",
    "Testimonials?",
    "Portfolio",
    "Gallery",
    "Team",
    "Blog",
    "Case\\s+Studies",
    "Privacy\\s+Policy",
    "Terms(?:\\s+of\\s+Service)?",
    "Onboarding",
    "Dashboard",
    "Feed",
    "Profile",
    "Settings",
)
_KNOWN_PAGE_ITEM_RE = "(?:" + "|".join(_KNOWN_PAGE_NAMES) + ")"
_PAGE_LIST_SEP_RE = r"\s*(?:,\s*(?:\band\b|\bor\b)?|/|&|\band\b|\bor\b)\s*"
_KNOWN_PAGE_LIST_BEFORE_WORD_RE = re.compile(
    rf"({_KNOWN_PAGE_ITEM_RE}(?:{_PAGE_LIST_SEP_RE}{_KNOWN_PAGE_ITEM_RE})+)\s+(?:pages?|screens?|sections?)\b",
    re.IGNORECASE,
)
_BARE_KNOWN_PAGE_LIST_RE = re.compile(
    rf"(?:^|:\s*)({_KNOWN_PAGE_ITEM_RE}(?:{_PAGE_LIST_SEP_RE}{_KNOWN_PAGE_ITEM_RE})+)\s*$",
    re.IGNORECASE,
)
_SINGLE_NAMED_PAGE_RE = re.compile(
    r"\b(" + "|".join(_KNOWN_PAGE_NAMES) + r")\s+(?:page|screen)\b",
    re.IGNORECASE,
)
_PAGE_COUNT_RE = re.compile(
    r"\b(\d+|a\s+few|several|couple(?:\s+of)?)\s*(?:-|\s)?(?:pages?|screens?)\b",
    re.IGNORECASE,
)

# --- Features ---
_FEATURE_LEXICON: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bcontact\s+form\b", re.I), "Contact form"),
    (re.compile(r"\b(?:lead|inquiry|quote|application|signup)\s+form\b", re.I), "Lead / inquiry form"),
    (re.compile(r"\b(?:newsletter(?:\s+(?:signup|form|integration))?|email\s+capture|mailing\s+list)\b", re.I), "Newsletter signup"),
    (re.compile(r"\b(?:user\s+(?:login|accounts?|auth(?:entication)?|registration|profiles?)|login|sign[- ]?in|sign[- ]?up|authentication|sso|oauth|member(?:ship)?\s+(?:area|portal)|role-based\s+access)\b", re.I), "User login / accounts"),
    (re.compile(r"\b(?:stripe(?:\s+(?:checkout|payments?))?|paypal|apple\s+pay|online\s+payments?|payments?|checkout|shopping\s+cart|cart|subscriptions?|recurring\s+billing|invoicing|donations?)\b", re.I), "Payments / checkout"),
    (re.compile(r"\b(?:(?:appointment|calendar|online)\s+booking(?:\s+(?:system|calendar|widget))?|booking(?:\s+(?:system|calendar))?|reservations?|scheduling|calendly)\b", re.I), "Booking / scheduling"),
    (re.compile(r"\b(?:cms|content\s+management)\b", re.I), "CMS"),
    (re.compile(r"\bblog\b", re.I), "Blog"),
    (re.compile(r"\b(?:search\s+(?:bar|functionality|feature)|search)\b", re.I), "Search"),
    (re.compile(r"\b(?:filter(?:ing|s)?|sorting)\b", re.I), "Filtering & sorting"),
    (re.compile(r"\b(?:multi-?lingual|multi-?language|translations?)\b", re.I), "Multi-language support"),
    (re.compile(r"\bdark\s+mode\b", re.I), "Dark mode"),
    (re.compile(r"\b(?:google\s+maps?|interactive\s+map)\b", re.I), "Map integration"),
    (re.compile(r"\b(?:live\s+chat|chat\s+widget|chatbot)\b", re.I), "Live chat"),
    (re.compile(r"\b(?:google\s+analytics|analytics)\b", re.I), "Analytics"),
    (re.compile(r"\b(?:seo\s+(?:setup|optimization)|seo)\b", re.I), "SEO setup"),
    (re.compile(r"\b(?:email\s+notifications?|sms\s+notifications?|push\s+notifications?)\b", re.I), "Notifications"),
    (re.compile(r"\b(?:crm\s+integration|api\s+integration)\b", re.I), "API / CRM integration"),
    (re.compile(r"\bfile\s+upload\b", re.I), "File upload"),
    (re.compile(r"\b(?:pdf|csv)\s+export\b", re.I), "Data export"),
    (re.compile(r"\b(?:e-?commerce)\b", re.I), "E-commerce"),
)

# --- Deadline ---
_MONTH_YEAR_OR_QUARTER_RE = re.compile(
    r"\b(?:(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
    r"Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+20\d{2}|"
    r"Q[1-4]\s+20\d{2}|end\s+of\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|"
    r"Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?))\b",
    re.IGNORECASE,
)

# --- Definition of Done / Approver ---
_APPROVER_RE = re.compile(
    r"(?:([A-Z][a-z]{1,25}(?:\s+[A-Z][a-z]{1,25})?(?:\s*\([^)]{2,40}\))?|(?i:our\s+(?:CEO|CTO|CMO|PM|founder|marketing\s+(?:director|lead)|team|board)|the\s+(?:founder|CEO|client)|I|we))\s+(?i:will\s+)?(?i:give\s+final\s+approval|signs?\s+off|approves?|review\s+and\s+approve)|"
    r"(?i:(?:final\s+)?(?:approval|sign[- ]?off)\s+(?:by|from)\s+([^,.;\n]+))|"
    r"(?i:approver\s*(?::|is)\s*([^,.;\n]+))|"
    r"(?i:(?:definition\s+of\s+done|done\s+when|acceptance\s+criteria|ready\s+to\s+launch\s+when|launch\s+criteria)\s*(?::|-)?\s*([^.;\n]+)))",
)
_VAGUE_DONE_RE = re.compile(r"\b(?:looks?\s+good|everyone\s+is\s+happy|feels?\s+right)\b", re.I)

# --- Content & Assets ---
_ASSET_TOKEN_RE = r"(?:copywriting|copy|text|content|images?|photos?|photography|logo|brand\s+assets?|brand\s+kit|icons?|videos?|assets?)"
_ASSET_COMPOUND_RE = rf"{_ASSET_TOKEN_RE}(?:\s*(?:,|and|&)\s*{_ASSET_TOKEN_RE})*"
_CLIENT_PROVIDES_ASSETS_RE = re.compile(
    rf"(?:(?:we|our\s+team|client|i)(?:'ll|\s+will|\s+can)?\s+(?:already\s+)?(?:provide|supply|send|share|deliver|have)\s+[^,.;\n]*?{_ASSET_COMPOUND_RE}|"
    rf"{_ASSET_COMPOUND_RE}\s+(?:are|is)\s+(?:ready|provided|supplied|attached|in\s+(?:google\s+)?drive|available)|"
    rf"already\s+have\s+(?:a\s+|the\s+|our\s+)?{_ASSET_COMPOUND_RE})",
    re.IGNORECASE,
)
_PROVIDER_SUPPLIES_ASSETS_RE = re.compile(
    rf"(?:(?:you|freelancer|agency|designer|developer|team)\s+(?:will\s+|to\s+)?(?:write|create|draft|source|provide|supply)\s+[^,.;\n]*?{_ASSET_COMPOUND_RE}|"
    rf"(?:need|include|require)\s+(?:help\s+(?:with|writing)\s+)?(?:copywriting|copy|text|stock\s+photos?|photography|logo\s+design))",
    re.IGNORECASE,
)
_MISSING_ASSETS_RE = re.compile(
    rf"(?:(?:don['’]?t|do\s+not|haven['’]?t|have\s+not|still\s+need\s+to|no)\s+(?:have\s+|written\s+|got\s+)?[^,.;\n]*?{_ASSET_COMPOUND_RE}(?:\s+(?:yet|ready|written))?|"
    rf"placeholder\s+(?:text|images?|content)|tbd\s+on\s+(?:copy|content|assets?))",
    re.IGNORECASE,
)

# --- Budget ---
_BUDGET_CONTEXT_NUM_RE = re.compile(
    r"\b(?:budget|cap|spend|max\s+spend|price\s+range)\s*(?::|is|of|around|roughly|about|up\s+to|~)?\s*(\d[\d,]*(?:\.\d+)?\s*[kKmM]?)\b",
    re.IGNORECASE,
)
_NO_BUDGET_RE = re.compile(
    r"\b(?:no\s+budget\s+(?:set|decided|yet)|haven['’]?t\s+set\s+a\s+budget|budget\s+(?:is\s+)?(?:tbd|open|flexible|unknown|not\s+sure))\b",
    re.IGNORECASE,
)

# --- Platform / Tech ---
_TECH_LEXICON: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bwordpress\b", re.I), "WordPress"),
    (re.compile(r"\bwebflow\b", re.I), "Webflow"),
    (re.compile(r"\bshopify\b", re.I), "Shopify"),
    (re.compile(r"\bwoocommerce\b", re.I), "WooCommerce"),
    (re.compile(r"\bsquarespace\b", re.I), "Squarespace"),
    (re.compile(r"\bwix\b", re.I), "Wix"),
    (re.compile(r"\bframer\b", re.I), "Framer"),
    (re.compile(r"\bghost\b", re.I), "Ghost"),
    (re.compile(r"\bnext\.?js\b", re.I), "Next.js"),
    (re.compile(r"\breact\s+native\b", re.I), "React Native"),
    (re.compile(r"\breact\b", re.I), "React"),
    (re.compile(r"\bvue(?:\.?js)?\b", re.I), "Vue"),
    (re.compile(r"\bnuxt\b", re.I), "Nuxt"),
    (re.compile(r"\bsvelte(?:kit)?\b", re.I), "Svelte"),
    (re.compile(r"\bangular\b", re.I), "Angular"),
    (re.compile(r"\bfastapi\b", re.I), "FastAPI"),
    (re.compile(r"\bdjango\b", re.I), "Django"),
    (re.compile(r"\bflask\b", re.I), "Flask"),
    (re.compile(r"\bnode\.?js\b", re.I), "Node.js"),
    (re.compile(r"\blaravel\b", re.I), "Laravel"),
    (re.compile(r"\bruby\s+on\s+rails|rails\b", re.I), "Ruby on Rails"),
    (re.compile(r"\bflutter\b", re.I), "Flutter"),
    (re.compile(r"\btailwind(?:\s+css)?\b", re.I), "Tailwind CSS"),
    (re.compile(r"\b(?:static\s+html|html\s*/\s*css|plain\s+html)\b", re.I), "HTML/CSS"),
    (re.compile(r"\bsupabase\b", re.I), "Supabase"),
    (re.compile(r"\bfirebase\b", re.I), "Firebase"),
    (re.compile(r"\bcustom[- ]built\b", re.I), "Custom build"),
)

# --- Design Direction ---
_DESIGN_REF_URL_RE = re.compile(
    r"(?:(?:like|inspired\s+by|similar\s+to|references?\s*[: ]*|examples?\s*[: ]*)\s*"
    r"(?:https?://\S+|\b[a-z0-9-]+\.(?:com|io|app|co|org|net|design|dev)\b"
    r"(?:\s*(?:,|and|&)\s*(?:https?://\S+|\b[a-z0-9-]+\.(?:com|io|app|co|org|net|design|dev)\b))*)|"
    r"https?://\S+|"
    r"\b(?!(?:godaddy|namecheap|cloudflare|vercel|netlify|bluehost|siteground|heroku)\.)"
    r"[a-z0-9-]{2,}\.(?:com|io|app|design|dev)\b"
    r"(?:\s*(?:,|and|&)\s*(?:https?://\S+|\b[a-z0-9-]{2,}\.(?:com|io|app|design|dev)\b))*)",
    re.IGNORECASE,
)
_DESIGN_FILE_OR_BRAND_RE = re.compile(
    r"(?:\b(?:figma(?:\s+(?:file|link|design|mockups?))?|wireframes?|mockups?|brand\s+guidelines|style\s+guide|design\s+system)\b|"
    r"\bbrand\s+colou?rs?\s*(?::|are|is)?\s*(?:[^.;\n]*?#[0-9a-fA-F]{3,6}(?:\s*(?:,|and|&)\s*#[0-9a-fA-F]{3,6})*|[^,.;\n]+)|"
    r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b)",
    re.IGNORECASE,
)

# --- Hosting & Domain ---
_HOSTING_RE = re.compile(
    r"(?:(?:already\s+own|own|have|buy|register|need|set\s+up|setup|handle|deploy(?:ed|ment)?\s+to|hosted\s+on|hosting\s+on)\s+[^,.;\n]*?"
    r"\b(?:domain(?:\s+name)?|hosting|dns|ssl|godaddy|namecheap|cloudflare|vercel|netlify|aws|digitalocean|bluehost|siteground|render|heroku|our\s+server)\b[^,.;\n]*|"
    r"\b(?:domain(?:\s+name)?|hosting)\b[^,.;\n]*)",
    re.IGNORECASE,
)

# --- Revisions ---
_CONCRETE_REVISIONS_RE = re.compile(
    r"\b(\d+|one|two|three|four|five)\s+(?:rounds?\s+of\s+|review\s+|feedback\s+)?revisions?\b|"
    r"\brevisions?\s*(?::|include[sd]?|capped\s+at)\s*(\d+|one|two|three|four|five)(?:\s+rounds?)?\b|"
    r"\b(\d+|one|two|three|four|five)\s+(?:feedback|review)\s+rounds?\b",
    re.IGNORECASE,
)
_VAGUE_REVISIONS_RE = re.compile(
    r"\b(?:unlimited\s+revisions?|a\s+(?:few|couple(?:\s+of)?)\s+(?:revisions?|rounds?|tweaks)|"
    r"some\s+revisions?|revisions?\s+(?:tbd|to\s+be\s+decided))\b",
    re.IGNORECASE,
)

_TRAILING_NEGATION_RE = re.compile(
    r"^\s*(?:is\s+|are\s+)?(?:not\s+needed|not\s+required|isn['’]?t\s+needed|aren['’]?t\s+needed|out\s+of\s+scope)\b",
    re.IGNORECASE,
)


def _overlaps(a_start: int, a_end: int, b_start: int, b_end: int) -> bool:
    return a_start < b_end and b_start < a_end


def _is_injection_phrase(phrase_text: str) -> bool:
    return bool(PROMPT_INJECTION_RE.search(phrase_text))


def _clause_for_match(phrase: PhraseSpan, abs_start: int, abs_end: int) -> tuple[str, int, int]:
    rel_s = abs_start - phrase.start
    rel_e = abs_end - phrase.start
    c_start, c_end = find_local_clause_bounds(phrase.text, rel_s, rel_e)
    return phrase.text[c_start:c_end], phrase.start + c_start, phrase.start + c_end


def _has_hedge(clause_text: str) -> str | None:
    match = HEDGE_RE.search(clause_text)
    return match.group(0) if match else None


def _is_negated_in_clause(clause_text: str, rel_start_in_clause: int, rel_end_in_clause: int) -> bool:
    before = clause_text[:rel_start_in_clause]
    after = clause_text[rel_end_in_clause:]
    return bool(NEGATION_CUE_RE.search(before) or _TRAILING_NEGATION_RE.match(after))


def detect_vague_terms(
    text: str,
    phrases: list[PhraseSpan],
    source: SourceKind = "original",
) -> list[VagueTermMatch]:
    """Identify vague words, hedges, and relative dates with exact offsets."""
    matches: list[VagueTermMatch] = []
    occupied: list[tuple[int, int]] = []

    for phrase in phrases:
        if _is_injection_phrase(phrase.text):
            continue
        for spec in VAGUE_PATTERN_SPECS:
            for m in spec.regex.finditer(phrase.text):
                abs_s = phrase.start + m.start()
                abs_e = phrase.start + m.end()
                if any(_overlaps(abs_s, abs_e, os, oe) for os, oe in occupied):
                    continue
                occupied.append((abs_s, abs_e))
                matches.append(
                    VagueTermMatch(
                        id=f"{source}_v{len(matches) + 1}",
                        word=text[abs_s:abs_e],
                        start=abs_s,
                        end=abs_e,
                        category=spec.category,  # type: ignore[arg-type]
                        missing_decision=spec.missing_decision,
                        field=spec.field_hint,
                        source=source,
                    )
                )

    matches.sort(key=lambda item: item.start)
    for idx, item in enumerate(matches, start=1):
        item.id = f"{source}_v{idx}"
    return matches


def _make_item(
    *,
    counter: int,
    field: FieldKey,
    status: str,
    value: str,
    quote: str,
    start: int,
    end: int,
    source: SourceKind,
    reason: str | None = None,
    highlight_start: int | None = None,
    highlight_end: int | None = None,
    vague_terms: list[VagueTermMatch] | None = None,
) -> ExtractedItem:
    spec = FIELD_MAP[field]
    return ExtractedItem(
        id=f"{source}_r{counter}",
        field=field,
        field_label=spec.label,
        status=status,  # type: ignore[arg-type]
        value=value,
        quote=quote,
        start=start,
        end=end,
        highlight_start=highlight_start if highlight_start is not None else start,
        highlight_end=highlight_end if highlight_end is not None else end,
        source=source,
        reason=reason,
        vague_terms=vague_terms or [],
        engine="rules",
        verified_in_source=True,
    )


def extract_with_rules(
    text: str,
    phrases: list[PhraseSpan],
    vague_terms: list[VagueTermMatch],
    source: SourceKind = "original",
) -> list[ExtractedItem]:
    """Extract all grounded field items deterministically from source phrases."""
    items: list[ExtractedItem] = []
    negated_spans: list[tuple[int, int]] = []
    claimed_page_spans: list[tuple[int, int]] = []

    def next_id() -> int:
        return len(items) + 1

    def clause_vague(c_start: int, c_end: int, field: FieldKey) -> list[VagueTermMatch]:
        return [
            vt
            for vt in vague_terms
            if _overlaps(vt.start, vt.end, c_start, c_end)
            and (vt.field is None or vt.field == field or vt.category == "hedge")
        ]

    # Pass 1: Extract explicit pages lists first so "Blog" in "Pages: Home, Blog" isn't duplicated as a feature.
    for phrase in phrases:
        if _is_injection_phrase(phrase.text):
            continue

        # Pattern 1a: "Pages: Home, About, Contact, and maybe a blog"
        for m in _PAGES_HEADER_LIST_RE.finditer(phrase.text):
            raw_list = m.group(1)
            list_abs_start = phrase.start + m.start(1)
            parts = re.split(r"\s*(?:,\s*(?:\band\b|\bplus\b)?|/|\band\b|\bplus\b)\s*", raw_list)
            confirmed_parts: list[str] = []
            first_conf_start: int | None = None
            last_conf_end: int | None = None
            cursor = 0

            for part in parts:
                if not part.strip():
                    continue
                rel_idx = raw_list.find(part, cursor)
                if rel_idx == -1:
                    continue
                cursor = rel_idx + len(part)
                p_abs_s = list_abs_start + rel_idx
                p_abs_e = p_abs_s + len(part)
                clean_part = part.strip(" :-")
                if not clean_part:
                    continue
                hedge = _has_hedge(clean_part)
                if hedge:
                    items.append(
                        _make_item(
                            counter=next_id(),
                            field="pages",
                            status="unclear",
                            value=clean_part,
                            quote=text[p_abs_s:p_abs_e],
                            start=p_abs_s,
                            end=p_abs_e,
                            source=source,
                            reason=f'Hedged with "{hedge}" — confirm whether this page is in scope',
                            vague_terms=clause_vague(p_abs_s, p_abs_e, "pages"),
                        )
                    )
                    claimed_page_spans.append((p_abs_s, p_abs_e))
                else:
                    # Skip vague tails like "etc."
                    if re.fullmatch(r"(?:etc\.?|and\s+more|more)", clean_part, re.I):
                        items.append(
                            _make_item(
                                counter=next_id(),
                                field="pages",
                                status="unclear",
                                value=clean_part,
                                quote=text[p_abs_s:p_abs_e],
                                start=p_abs_s,
                                end=p_abs_e,
                                source=source,
                                reason='Open-ended list ("etc.") — confirm the complete page list',
                                vague_terms=clause_vague(p_abs_s, p_abs_e, "pages"),
                            )
                        )
                        continue
                    confirmed_parts.append(clean_part.title() if clean_part.islower() else clean_part)
                    if first_conf_start is None:
                        first_conf_start = phrase.start + m.start()
                    last_conf_end = p_abs_e
                    claimed_page_spans.append((p_abs_s, p_abs_e))

            if confirmed_parts and first_conf_start is not None and last_conf_end is not None:
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="pages",
                        status="confirmed",
                        value=", ".join(confirmed_parts),
                        quote=text[first_conf_start:last_conf_end],
                        start=first_conf_start,
                        end=last_conf_end,
                        source=source,
                    )
                )

        # Pattern 1b: "Home, Shop, Product, About, and Contact pages" or bare list "Home, Services, About, Contact"
        for page_list_re in (_KNOWN_PAGE_LIST_BEFORE_WORD_RE, _BARE_KNOWN_PAGE_LIST_RE):
            for m in page_list_re.finditer(phrase.text):
                abs_s = phrase.start + m.start(1) if page_list_re is _BARE_KNOWN_PAGE_LIST_RE else phrase.start + m.start()
                abs_e = phrase.start + m.end(1) if page_list_re is _BARE_KNOWN_PAGE_LIST_RE else phrase.start + m.end()
                if any(_overlaps(abs_s, abs_e, cs, ce) for cs, ce in claimed_page_spans):
                    continue
                clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
                raw_items = re.split(r"\s*(?:,\s*(?:\band\b|\bor\b)?|/|&|\band\b|\bor\b)\s*", m.group(1).strip())
                clean_pages = [p.strip() for p in raw_items if p.strip()]
                hedge = _has_hedge(clause)
                if hedge or re.search(r"\bor\b", m.group(1), re.I):
                    reason = (
                        f'Hedged with "{hedge}" — confirm exact pages'
                        if hedge
                        else 'Uses "or" — confirm which pages are included'
                    )
                    items.append(
                        _make_item(
                            counter=next_id(),
                            field="pages",
                            status="unclear",
                            value=", ".join(clean_pages),
                            quote=text[abs_s:abs_e],
                            start=abs_s,
                            end=abs_e,
                            source=source,
                            reason=reason,
                            vague_terms=clause_vague(c_abs_s, c_abs_e, "pages"),
                        )
                    )
                elif clean_pages:
                    items.append(
                        _make_item(
                            counter=next_id(),
                            field="pages",
                            status="confirmed",
                            value=", ".join(p.title() if p.islower() else p for p in clean_pages),
                            quote=text[abs_s:abs_e],
                            start=abs_s,
                            end=abs_e,
                            source=source,
                        )
                    )
                claimed_page_spans.append((abs_s, abs_e))

        # Pattern 1c: Individual "<Name> page"
        for m in _SINGLE_NAMED_PAGE_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            if any(_overlaps(abs_s, abs_e, cs, ce) for cs, ce in claimed_page_spans):
                continue
            clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
            rel_s = abs_s - c_abs_s
            rel_e = abs_e - c_abs_s
            page_name = m.group(1).strip().title()
            if _is_negated_in_clause(clause, rel_s, rel_e):
                negated_spans.append((abs_s, abs_e))
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="pages",
                        status="confirmed_out_of_scope",
                        value=f"{page_name} page: not required",
                        quote=clause.strip(),
                        start=c_abs_s + (len(clause) - len(clause.lstrip())),
                        end=c_abs_e - (len(clause) - len(clause.rstrip())),
                        highlight_start=abs_s,
                        highlight_end=abs_e,
                        source=source,
                    )
                )
            else:
                hedge = _has_hedge(clause)
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="pages",
                        status="unclear" if hedge else "confirmed",
                        value=page_name,
                        quote=text[abs_s:abs_e],
                        start=abs_s,
                        end=abs_e,
                        source=source,
                        reason=f'Hedged with "{hedge}"' if hedge else None,
                        vague_terms=clause_vague(c_abs_s, c_abs_e, "pages") if hedge else [],
                    )
                )
            claimed_page_spans.append((abs_s, abs_e))

        # Pattern 1d: Page count only ("5 pages", "around 5 pages", "a few pages")
        for m in _PAGE_COUNT_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            if any(_overlaps(abs_s, abs_e, cs, ce) for cs, ce in claimed_page_spans):
                continue
            clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
            hedge = _has_hedge(clause)
            qty = m.group(1)
            is_vague_qty = not qty.isdigit()
            reason = (
                f'Vague page count ("{m.group(0)}") — exact pages needed'
                if is_vague_qty
                else (
                    f'Hedged count ("{hedge}") and exact page names not listed'
                    if hedge
                    else f'{m.group(0)} mentioned, but exact page names are not specified'
                )
            )
            items.append(
                _make_item(
                    counter=next_id(),
                    field="pages",
                    status="unclear",
                    value=m.group(0),
                    quote=text[abs_s:abs_e],
                    start=abs_s,
                    end=abs_e,
                    source=source,
                    reason=reason,
                    vague_terms=clause_vague(c_abs_s, c_abs_e, "pages"),
                )
            )
            claimed_page_spans.append((abs_s, abs_e))

    # Pass 2: Extract remaining 10 fields per phrase.
    for phrase in phrases:
        if _is_injection_phrase(phrase.text):
            continue

        # --- 1. Project Type ---
        matched_pt_spans: list[tuple[int, int]] = []
        for pattern, label in _PROJECT_TYPE_RULES:
            for m in pattern.finditer(phrase.text):
                abs_s = phrase.start + m.start()
                abs_e = phrase.start + m.end()
                if any(_overlaps(abs_s, abs_e, ms, me) for ms, me in matched_pt_spans):
                    continue
                if any(_overlaps(abs_s, abs_e, cs, ce) for cs, ce in claimed_page_spans):
                    continue
                prefix = phrase.text[: m.start()]
                if _REF_SITE_PREFIX_RE.search(prefix):
                    continue
                matched_pt_spans.append((abs_s, abs_e))
                clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
                rel_s = abs_s - c_abs_s
                rel_e = abs_e - c_abs_s

                if _is_negated_in_clause(clause, rel_s, rel_e):
                    negated_spans.append((abs_s, abs_e))
                    q_s = c_abs_s + (len(clause) - len(clause.lstrip()))
                    q_e = c_abs_e - (len(clause) - len(clause.rstrip()))
                    items.append(
                        _make_item(
                            counter=next_id(),
                            field="project_type",
                            status="confirmed_out_of_scope",
                            value=f"{label}: not required",
                            quote=text[q_s:q_e],
                            start=q_s,
                            end=q_e,
                            highlight_start=abs_s,
                            highlight_end=abs_e,
                            source=source,
                        )
                    )
                    continue

                hedge = _has_hedge(clause)
                ambiguous_or = bool(re.search(r"\b(?:website|site|app)\s+or\s+(?:website|site|app|mobile)\b", clause, re.I))
                if hedge or ambiguous_or:
                    reason = (
                        f'Hedged with "{hedge}" — confirm project type'
                        if hedge
                        else 'Ambiguous "or" choice — confirm exact project type'
                    )
                    items.append(
                        _make_item(
                            counter=next_id(),
                            field="project_type",
                            status="unclear",
                            value=label,
                            quote=text[abs_s:abs_e],
                            start=abs_s,
                            end=abs_e,
                            source=source,
                            reason=reason,
                            vague_terms=clause_vague(c_abs_s, c_abs_e, "project_type"),
                        )
                    )
                else:
                    # Include compact leading phrase up to project type if short (e.g. "Build a modern website")
                    phrase_slice = phrase.text[: m.end()].strip()
                    use_phrase_quote = (
                        len(phrase_slice) <= 45
                        and m.start() > 0
                        and not _has_hedge(phrase_slice)
                    )
                    q_s = phrase.start if use_phrase_quote else abs_s
                    q_e = abs_e
                    items.append(
                        _make_item(
                            counter=next_id(),
                            field="project_type",
                            status="confirmed",
                            value=label,
                            quote=text[q_s:q_e],
                            start=q_s,
                            end=q_e,
                            highlight_start=abs_s,
                            highlight_end=abs_e,
                            source=source,
                        )
                    )

        # --- 3. Features ---
        matched_feat_spans: list[tuple[int, int]] = []
        for pattern, feat_label in _FEATURE_LEXICON:
            for m in pattern.finditer(phrase.text):
                abs_s = phrase.start + m.start()
                abs_e = phrase.start + m.end()
                if any(_overlaps(abs_s, abs_e, fs, fe) for fs, fe in matched_feat_spans):
                    continue
                if any(_overlaps(abs_s, abs_e, cs, ce) for cs, ce in claimed_page_spans):
                    continue
                # Do not double-extract e-commerce if already matched as "E-commerce store" project type
                if feat_label == "E-commerce" and any(
                    _overlaps(abs_s, abs_e, ps, pe) for ps, pe in matched_pt_spans
                ):
                    continue
                matched_feat_spans.append((abs_s, abs_e))
                clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
                rel_s = abs_s - c_abs_s
                rel_e = abs_e - c_abs_s

                if _is_negated_in_clause(clause, rel_s, rel_e):
                    negated_spans.append((abs_s, abs_e))
                    q_s = c_abs_s + (len(clause) - len(clause.lstrip()))
                    q_e = c_abs_e - (len(clause) - len(clause.rstrip()))
                    short_name = feat_label.split(" / ")[0]
                    items.append(
                        _make_item(
                            counter=next_id(),
                            field="features",
                            status="confirmed_out_of_scope",
                            value=f"{short_name}: not required",
                            quote=text[q_s:q_e],
                            start=q_s,
                            end=q_e,
                            highlight_start=abs_s,
                            highlight_end=abs_e,
                            source=source,
                        )
                    )
                    continue

                hedge = _has_hedge(clause)
                if hedge:
                    q_s = c_abs_s + (len(clause) - len(clause.lstrip()))
                    q_e = c_abs_e - (len(clause) - len(clause.rstrip()))
                    items.append(
                        _make_item(
                            counter=next_id(),
                            field="features",
                            status="unclear",
                            value=feat_label,
                            quote=text[q_s:q_e],
                            start=q_s,
                            end=q_e,
                            highlight_start=abs_s,
                            highlight_end=abs_e,
                            source=source,
                            reason=f'Hedged with "{hedge}" — confirm whether this feature is in scope',
                            vague_terms=clause_vague(c_abs_s, c_abs_e, "features"),
                        )
                    )
                else:
                    items.append(
                        _make_item(
                            counter=next_id(),
                            field="features",
                            status="confirmed",
                            value=feat_label,
                            quote=text[abs_s:abs_e],
                            start=abs_s,
                            end=abs_e,
                            source=source,
                        )
                    )

        # --- 4. Deadline ---
        date_matched_spans: list[tuple[int, int]] = []
        for m in EXPLICIT_DATE_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            date_matched_spans.append((abs_s, abs_e))
            clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
            hedge = _has_hedge(clause)
            if hedge or re.search(r"\b(?:aiming\s+for|hoping\s+for|hopefully|target\s+around)\b", clause, re.I):
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="deadline",
                        status="unclear",
                        value=text[abs_s:abs_e],
                        quote=clause.strip(),
                        start=c_abs_s + (len(clause) - len(clause.lstrip())),
                        end=c_abs_e - (len(clause) - len(clause.rstrip())),
                        highlight_start=abs_s,
                        highlight_end=abs_e,
                        source=source,
                        reason=f'Hedged date ({hedge or "tentative"}) — confirm whether {text[abs_s:abs_e]} is a hard deadline',
                        vague_terms=clause_vague(c_abs_s, c_abs_e, "deadline"),
                    )
                )
            else:
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="deadline",
                        status="confirmed",
                        value=text[abs_s:abs_e],
                        quote=text[abs_s:abs_e],
                        start=abs_s,
                        end=abs_e,
                        source=source,
                    )
                )

        for m in _MONTH_YEAR_OR_QUARTER_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            if any(_overlaps(abs_s, abs_e, ds, de) for ds, de in date_matched_spans):
                continue
            date_matched_spans.append((abs_s, abs_e))
            items.append(
                _make_item(
                    counter=next_id(),
                    field="deadline",
                    status="unclear",
                    value=text[abs_s:abs_e],
                    quote=text[abs_s:abs_e],
                    start=abs_s,
                    end=abs_e,
                    source=source,
                    reason=f'"{text[abs_s:abs_e]}" gives a window but no exact calendar day',
                    vague_terms=clause_vague(abs_s, abs_e, "deadline"),
                )
            )

        for vt in vague_terms:
            if vt.start < phrase.start or vt.end > phrase.end:
                continue
            if vt.category in ("vague_timeline", "relative_date"):
                if any(_overlaps(vt.start, vt.end, ds, de) for ds, de in date_matched_spans):
                    continue
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="deadline",
                        status="unclear",
                        value=vt.word,
                        quote=vt.word,
                        start=vt.start,
                        end=vt.end,
                        source=source,
                        reason=f'"{vt.word}": {vt.missing_decision.lower()}',
                        vague_terms=[vt],
                    )
                )

        # --- 5. Definition of Done / Approver ---
        for m in _APPROVER_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
            hedge = _has_hedge(clause)
            vague_done = _VAGUE_DONE_RE.search(clause)
            raw_quote = text[abs_s:abs_e].strip()
            if hedge or vague_done:
                reason = (
                    f'Hedged with "{hedge}" — confirm final approver / acceptance criteria'
                    if hedge
                    else 'Subjective done criteria ("looks good") — define objective sign-off checks'
                )
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="definition_of_done",
                        status="unclear",
                        value=raw_quote,
                        quote=raw_quote,
                        start=abs_s,
                        end=abs_e,
                        source=source,
                        reason=reason,
                        vague_terms=clause_vague(c_abs_s, c_abs_e, "definition_of_done"),
                    )
                )
            else:
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="definition_of_done",
                        status="confirmed",
                        value=raw_quote,
                        quote=raw_quote,
                        start=abs_s,
                        end=abs_e,
                        source=source,
                    )
                )

        # --- 6. Content & Assets ---
        matched_asset_spans: list[tuple[int, int]] = []
        for m in _MISSING_ASSETS_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            matched_asset_spans.append((abs_s, abs_e))
            items.append(
                _make_item(
                    counter=next_id(),
                    field="content_assets",
                    status="unclear",
                    value=text[abs_s:abs_e],
                    quote=text[abs_s:abs_e],
                    start=abs_s,
                    end=abs_e,
                    source=source,
                    reason="Assets/copy not ready yet — confirm who will produce them and when",
                    vague_terms=clause_vague(abs_s, abs_e, "content_assets"),
                )
            )
        for m in _CLIENT_PROVIDES_ASSETS_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            if any(_overlaps(abs_s, abs_e, as_, ae) for as_, ae in matched_asset_spans):
                continue
            matched_asset_spans.append((abs_s, abs_e))
            clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
            hedge = _has_hedge(clause)
            items.append(
                _make_item(
                    counter=next_id(),
                    field="content_assets",
                    status="unclear" if hedge else "confirmed",
                    value=f"Client supplies ({text[abs_s:abs_e]})",
                    quote=text[abs_s:abs_e],
                    start=abs_s,
                    end=abs_e,
                    source=source,
                    reason=f'Hedged with "{hedge}" — confirm which assets client will deliver' if hedge else None,
                    vague_terms=clause_vague(c_abs_s, c_abs_e, "content_assets") if hedge else [],
                )
            )
        for m in _PROVIDER_SUPPLIES_ASSETS_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            if any(_overlaps(abs_s, abs_e, as_, ae) for as_, ae in matched_asset_spans):
                continue
            matched_asset_spans.append((abs_s, abs_e))
            clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
            hedge = _has_hedge(clause)
            items.append(
                _make_item(
                    counter=next_id(),
                    field="content_assets",
                    status="unclear" if hedge else "confirmed",
                    value=f"Provider supplies ({text[abs_s:abs_e]})",
                    quote=text[abs_s:abs_e],
                    start=abs_s,
                    end=abs_e,
                    source=source,
                    reason=f'Hedged with "{hedge}" — confirm copy/asset scope' if hedge else None,
                    vague_terms=clause_vague(c_abs_s, c_abs_e, "content_assets") if hedge else [],
                )
            )

        # --- 7. Budget ---
        matched_budget_spans: list[tuple[int, int]] = []
        for m in CURRENCY_AMOUNT_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            matched_budget_spans.append((abs_s, abs_e))
            clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
            hedge = _has_hedge(clause)
            q_s = c_abs_s + (len(clause) - len(clause.lstrip()))
            q_e = c_abs_e - (len(clause) - len(clause.rstrip()))
            if hedge:
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="budget",
                        status="unclear",
                        value=text[abs_s:abs_e],
                        quote=text[q_s:q_e],
                        start=q_s,
                        end=q_e,
                        highlight_start=abs_s,
                        highlight_end=abs_e,
                        source=source,
                        reason=f'Hedged with "{hedge}" — confirm firm budget or cap',
                        vague_terms=clause_vague(c_abs_s, c_abs_e, "budget"),
                    )
                )
            else:
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="budget",
                        status="confirmed",
                        value=text[abs_s:abs_e],
                        quote=text[abs_s:abs_e],
                        start=abs_s,
                        end=abs_e,
                        source=source,
                    )
                )

        for m in _BUDGET_CONTEXT_NUM_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            if any(_overlaps(abs_s, abs_e, bs, be) for bs, be in matched_budget_spans):
                continue
            matched_budget_spans.append((abs_s, abs_e))
            clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
            hedge = _has_hedge(clause)
            items.append(
                _make_item(
                    counter=next_id(),
                    field="budget",
                    status="unclear" if hedge else "confirmed",
                    value=m.group(1),
                    quote=text[abs_s:abs_e],
                    start=abs_s,
                    end=abs_e,
                    source=source,
                    reason=f'Hedged with "{hedge}" — confirm currency and exact budget' if hedge else None,
                    vague_terms=clause_vague(c_abs_s, c_abs_e, "budget") if hedge else [],
                )
            )

        for m in _NO_BUDGET_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            if any(_overlaps(abs_s, abs_e, bs, be) for bs, be in matched_budget_spans):
                continue
            matched_budget_spans.append((abs_s, abs_e))
            items.append(
                _make_item(
                    counter=next_id(),
                    field="budget",
                    status="unclear",
                    value=text[abs_s:abs_e],
                    quote=text[abs_s:abs_e],
                    start=abs_s,
                    end=abs_e,
                    source=source,
                    reason="No budget range confirmed yet",
                    vague_terms=clause_vague(abs_s, abs_e, "budget"),
                )
            )

        for vt in vague_terms:
            if vt.start < phrase.start or vt.end > phrase.end:
                continue
            if vt.category == "vague_budget":
                if any(_overlaps(vt.start, vt.end, bs, be) for bs, be in matched_budget_spans):
                    continue
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="budget",
                        status="unclear",
                        value=vt.word,
                        quote=vt.word,
                        start=vt.start,
                        end=vt.end,
                        source=source,
                        reason=f'"{vt.word}": {vt.missing_decision.lower()}',
                        vague_terms=[vt],
                    )
                )

        # --- 8. Hosting & Domain (run before platform_tech so "deploy to Vercel" goes to hosting) ---
        matched_hosting_spans: list[tuple[int, int]] = []
        for m in _HOSTING_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            if any(_overlaps(abs_s, abs_e, hs, he) for hs, he in matched_hosting_spans):
                continue
            matched_hosting_spans.append((abs_s, abs_e))
            clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
            rel_s = abs_s - c_abs_s
            rel_e = abs_e - c_abs_s
            if _is_negated_in_clause(clause, rel_s, rel_e):
                negated_spans.append((abs_s, abs_e))
                q_s = c_abs_s + (len(clause) - len(clause.lstrip()))
                q_e = c_abs_e - (len(clause) - len(clause.rstrip()))
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="hosting_domain",
                        status="confirmed_out_of_scope",
                        value="Hosting / domain setup: not required",
                        quote=text[q_s:q_e],
                        start=q_s,
                        end=q_e,
                        highlight_start=abs_s,
                        highlight_end=abs_e,
                        source=source,
                    )
                )
                continue

            hedge = _has_hedge(clause)
            items.append(
                _make_item(
                    counter=next_id(),
                    field="hosting_domain",
                    status="unclear" if hedge else "confirmed",
                    value=text[abs_s:abs_e].strip(),
                    quote=text[abs_s:abs_e].strip(),
                    start=abs_s,
                    end=abs_e,
                    source=source,
                    reason=f'Hedged with "{hedge}" — confirm domain & hosting ownership' if hedge else None,
                    vague_terms=clause_vague(c_abs_s, c_abs_e, "hosting_domain") if hedge else [],
                )
            )

        # --- 9. Platform / Tech ---
        matched_tech_spans: list[tuple[int, int]] = []
        for pattern, tech_label in _TECH_LEXICON:
            for m in pattern.finditer(phrase.text):
                abs_s = phrase.start + m.start()
                abs_e = phrase.start + m.end()
                if any(_overlaps(abs_s, abs_e, ts, te) for ts, te in matched_tech_spans):
                    continue
                if any(_overlaps(abs_s, abs_e, hs, he) for hs, he in matched_hosting_spans):
                    continue
                matched_tech_spans.append((abs_s, abs_e))
                clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
                rel_s = abs_s - c_abs_s
                rel_e = abs_e - c_abs_s
                if _is_negated_in_clause(clause, rel_s, rel_e):
                    negated_spans.append((abs_s, abs_e))
                    q_s = c_abs_s + (len(clause) - len(clause.lstrip()))
                    q_e = c_abs_e - (len(clause) - len(clause.rstrip()))
                    items.append(
                        _make_item(
                            counter=next_id(),
                            field="platform_tech",
                            status="confirmed_out_of_scope",
                            value=f"{tech_label}: excluded",
                            quote=text[q_s:q_e],
                            start=q_s,
                            end=q_e,
                            highlight_start=abs_s,
                            highlight_end=abs_e,
                            source=source,
                        )
                    )
                    continue

                hedge = _has_hedge(clause)
                ambiguous_or = bool(re.search(rf"\b{re.escape(m.group(0))}\s+or\s+\w+", clause, re.I) or re.search(rf"\w+\s+or\s+{re.escape(m.group(0))}\b", clause, re.I))
                if hedge or ambiguous_or:
                    reason = (
                        f'Hedged with "{hedge}" — confirm platform choice'
                        if hedge
                        else 'Alternative platforms mentioned ("or") — confirm one stack'
                    )
                    q_s = c_abs_s + (len(clause) - len(clause.lstrip()))
                    q_e = c_abs_e - (len(clause) - len(clause.rstrip()))
                    items.append(
                        _make_item(
                            counter=next_id(),
                            field="platform_tech",
                            status="unclear",
                            value=tech_label,
                            quote=text[q_s:q_e],
                            start=q_s,
                            end=q_e,
                            highlight_start=abs_s,
                            highlight_end=abs_e,
                            source=source,
                            reason=reason,
                            vague_terms=clause_vague(c_abs_s, c_abs_e, "platform_tech"),
                        )
                    )
                else:
                    items.append(
                        _make_item(
                            counter=next_id(),
                            field="platform_tech",
                            status="confirmed",
                            value=tech_label,
                            quote=text[abs_s:abs_e],
                            start=abs_s,
                            end=abs_e,
                            source=source,
                        )
                    )

        # --- 10. Design Direction ---
        matched_design_spans: list[tuple[int, int]] = []
        for pattern in (_DESIGN_REF_URL_RE, _DESIGN_FILE_OR_BRAND_RE):
            for m in pattern.finditer(phrase.text):
                abs_s = phrase.start + m.start()
                abs_e = phrase.start + m.end()
                if any(_overlaps(abs_s, abs_e, ds, de) for ds, de in matched_design_spans):
                    continue
                if any(_overlaps(abs_s, abs_e, hs, he) for hs, he in matched_hosting_spans):
                    continue
                matched_design_spans.append((abs_s, abs_e))
                clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
                hedge = _has_hedge(clause)
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="design_direction",
                        status="unclear" if hedge else "confirmed",
                        value=text[abs_s:abs_e].strip(),
                        quote=text[abs_s:abs_e].strip(),
                        start=abs_s,
                        end=abs_e,
                        source=source,
                        reason=f'Hedged with "{hedge}" — confirm design reference' if hedge else None,
                        vague_terms=clause_vague(c_abs_s, c_abs_e, "design_direction") if hedge else [],
                    )
                )

        for vt in vague_terms:
            if vt.start < phrase.start or vt.end > phrase.end:
                continue
            if vt.category == "vague_style":
                if any(_overlaps(vt.start, vt.end, ds, de) for ds, de in matched_design_spans):
                    continue
                items.append(
                    _make_item(
                        counter=next_id(),
                        field="design_direction",
                        status="unclear",
                        value=vt.word,
                        quote=vt.word,
                        start=vt.start,
                        end=vt.end,
                        source=source,
                        reason=f'"{vt.word}": {vt.missing_decision.lower()}',
                        vague_terms=[vt],
                    )
                )

        # --- 11. Revisions ---
        matched_rev_spans: list[tuple[int, int]] = []
        for m in _CONCRETE_REVISIONS_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            matched_rev_spans.append((abs_s, abs_e))
            clause, c_abs_s, c_abs_e = _clause_for_match(phrase, abs_s, abs_e)
            hedge = _has_hedge(clause)
            items.append(
                _make_item(
                    counter=next_id(),
                    field="revisions",
                    status="unclear" if hedge else "confirmed",
                    value=text[abs_s:abs_e],
                    quote=text[abs_s:abs_e],
                    start=abs_s,
                    end=abs_e,
                    source=source,
                    reason=f'Hedged with "{hedge}" — confirm fixed revision rounds' if hedge else None,
                    vague_terms=clause_vague(c_abs_s, c_abs_e, "revisions") if hedge else [],
                )
            )

        for m in _VAGUE_REVISIONS_RE.finditer(phrase.text):
            abs_s = phrase.start + m.start()
            abs_e = phrase.start + m.end()
            if any(_overlaps(abs_s, abs_e, rs, re_) for rs, re_ in matched_rev_spans):
                continue
            items.append(
                _make_item(
                    counter=next_id(),
                    field="revisions",
                    status="unclear",
                    value=text[abs_s:abs_e],
                    quote=text[abs_s:abs_e],
                    start=abs_s,
                    end=abs_e,
                    source=source,
                    reason="Vague revision expectation — agree on a specific round count",
                    vague_terms=clause_vague(abs_s, abs_e, "revisions"),
                )
            )

    return items
