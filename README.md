# Scopelight

_Formerly BriefReady._

> Paste a messy client request. Get a draft brief that separates **what the client actually said** from **what still needs their answer**, with no invented facts.

Scopelight checks one pasted request against 11 fixed fields (project type, pages, features, approver, deadline, content, budget, platform, design, hosting, revisions). Each field is labelled **Confirmed**, **Unclear** or **Missing**, quoting the client's exact words. From that it builds an editable brief, a checklist and up to 7 prioritised questions for the client.

## Quick start

```bash
pip install -r requirements-dev.txt
```

```bash
uvicorn app.main:app --reload
```

Open http://localhost:8000 for the landing page, or http://localhost:8000/app for the workspace. The workspace has three sample requests (vague, mostly clear, adversarial). `/app?sample=vague` opens one directly, and `/app?text=...` pre-fills the box.

Optional AI assist works with any OpenAI-compatible endpoint (Groq, OpenAI or a local model). Copy `.env.example` and set:

```bash
export LLM_API_KEY=...  LLM_BASE_URL=https://api.groq.com/openai/v1  LLM_MODEL=llama-3.3-70b-versatile
```

Without a key, the app runs fully offline on the rules engine.

## How "no invented facts" is enforced in code

| Guarantee | Mechanism |
|---|---|
| Every Confirmed/Unclear item quotes the request | `verify.py` locates every quote in the input (case-, whitespace- and smart-quote-tolerant). Quotes that can't be found are dropped and counted in `warnings` |
| Brief values are the client's own words | Values are substrings of the request. A paraphrased LLM value is replaced with the exact quote |
| The LLM can't upgrade a status | Status is recomputed by `rules.assess()` for every item. The LLM may only downgrade |
| Missing is computed, not guessed | Missing = one of the 11 slots with no surviving evidence |
| Prompt injection has no effect | Instruction-like sentences are quarantined and never used as evidence. Statuses are re-checked by code |
| The brief is a template | `compose.py` fills fixed fields from Confirmed items. Everything else reads **To be confirmed** |

`grounding` in every response re-checks all items against the original text. The UI shows it as "100% of N items traced to the client's words".

## API

| Method | Path | Body | Returns |
|---|---|---|---|
| `POST` | `/api/review` | `{"text": str (1–20,000), "use_llm": bool}` | `Review` (422 on empty or oversized input) |
| `POST` | `/api/update` | `{"original", "reply", "questions", "use_llm"}` | `{before, after, changes, brief_diff}` |
| `GET` | `/api/health` | — | `{"ok": true, "llm_available": bool}` |

Interactive docs are at `/api/docs`.

```bash
curl -s localhost:8000/api/review -H 'content-type: application/json' -d '{"text":"Build a modern website quickly"}'
```

## Labelling rules

- **Confirmed:** stated explicitly, with no hedge, in a clause that isn't a question. Explicit negations ("no login needed") are confirmed **exclusions**.
- **Unclear:** hedged (*maybe, ideally, if possible, or so*), vague (*modern, simple, ASAP, cheap*), relative dates (*next Friday, in 2 weeks*), asked as a question, or mentioned without the key detail (e.g. "budget" with no amount).
- **Missing:** no evidence at all.

Hedges are scoped to their sub-clause. In "5 pages: Home, About, Contact, maybe a blog", the pages are Confirmed and the blog is Unclear.

## Brand

**Scopelight** shines a light on a client request: what was actually said, and what is still in the dark. The icon (`app/static/icon.svg`, plus PNG sizes and a web manifest) is a spotlight beam falling on three brief lines in the status colours: green (confirmed), amber (unclear) and an outlined red line (missing). The palette is sky blue to cyan; green, amber and red are reserved for statuses.

## 3D front end

The landing page hero and the empty workspace run a real-time Three.js scene: words from a messy request swirl, then flip and fly onto three shelves (Confirmed, Unclear, Missing), while dashed "?" chips fill the Missing shelf. It pauses when off-screen or in a background tab, shows a still frame with `prefers-reduced-motion`, and falls back to the static HTML example without WebGL or JavaScript. Cards tilt in 3D under the pointer, sections reveal on scroll, and in the workspace the field tiles flip in and the readiness ring animates.

The landing page also has 10 small procedural 3D models, one per idea: stacked pages (scope), two people passing a package (responsibilities), a ticking clock (timeline), a medal (definition of done), a typing chat bubble (paste), a magnifier over a highlighted document (review), a paper plane (send), quote marks (quote check), a template with filled and dashed lines (template brief) and a shield (injection-proof). They're built in code (`models3d.js`), drawn by one shared renderer into each slot, animate faster when you hover their card, and fall back to the original icons without WebGL.

Three.js (r160, MIT) is bundled in `app/static/vendor/` so the app keeps working offline.

## Screens

| | |
|---|---|
| ![Hero](screenshots/1-hero.png) | ![Dark](screenshots/2-hero-dark.png) |
| ![3D models](screenshots/3-models.png) | ![Workspace](screenshots/4-app.png) |

## Client-reply loop

Paste the client's answers in the **Client reply** tab. Newer statements supersede older ones: a confirmed date in the reply replaces "quickly", and "No blog" turns "maybe a blog" into an exclusion. Numbered answers ("3. 20 Jan 2027") are matched to the question with that number when the rules can't classify the line by themselves. The UI shows which fields changed status and a before/after diff of the brief.

## Testing and evaluation

```bash
python -m pytest -q
```

```bash
python scripts/eval.py --verbose
```

There are 45 unit tests. They cover the verifier, hedges, negation, dates, budget, the PS example, prompt injection, edge inputs (empty, 20k chars, Hinglish, bullets, two projects), LLM timeout and malformed-JSON fallback, invented, paraphrased and upgraded LLM claims, the reply loop and the API.

**Golden set** (`evals/golden.jsonl`, 25 hand-labelled requests, 275 slot labels):

| Metric | Result | Target |
|---|---|---|
| Quote grounding rate | 100% | 100% |
| Invented facts in brief | 0 | 0 |
| Slot status accuracy | 99.6% | ≥ 85% |
| Missing-slot recall | 99.4% | ≥ 90% |
| Confirmed precision | 100% | ≥ 90% |

> **Caveat:** these 25 requests were written by the team while building the rules, and the lexicon was tuned against them. Expect lower numbers on unseen requests. Add the real anonymised client requests from Round 1 research to the golden set (as a held-out split) before quoting these figures.

## Layout

```
app/main.py              FastAPI app, routes, static serving
app/engine/models.py     Pydantic contracts
app/engine/text.py       clause segmentation with offsets, tolerant quote locator
app/engine/lexicon.py    slots, hedges, vague terms, patterns
app/engine/rules.py      deterministic extractor + shared status assessment
app/engine/llm.py        optional OpenAI-compatible extractor
app/engine/verify.py     quote verification, status re-check, merge, grounding
app/engine/compose.py    brief, checklist, questions
app/engine/pipeline.py   review + client-reply update
app/static/              landing.html (/), app.html (/app), app.js, theme.js, styles.css (no build step)
tests/  evals/golden.jsonl  scripts/eval.py
```

## Deploy

```bash
docker build -t briefready .
```

```bash
docker run -p 8000:8000 -e LLM_API_KEY=... briefready
```

The container honours `$PORT` (Render, Railway, Fly.io). It is stateless and has no database.

## Responsible design

- **Privacy:** nothing is stored. With AI assist on, the request is sent to the configured provider, and the UI says so.
- **Security:** 20k-char input limit, request treated as data, secrets only via env vars, 20 s LLM timeout, CORS off unless `CORS_ORIGINS` is set, `nosniff` and `no-store` headers.
- **Human oversight:** every output is a draft. The tool never contacts the client.
- **Accessibility:** status is shown as text labels as well as colour, tabs are keyboard-navigable (arrow keys), results are `aria-live`, focus is visible, reduced motion is respected, and light and dark themes are supported.
- **Limitations:** the rules are English-first, with a few Hinglish words. Sarcasm and implied requirements are missed. Features outside the lexicon need AI assist or lexicon growth. "user-friendly"/"simple" flag design as Unclear even when used about a feature.

## Disclosure

- **Libraries:** FastAPI, Pydantic, httpx, Uvicorn, pytest, Three.js r160 (MIT, bundled with its licence in `app/static/vendor/`). Playwright was used for local UI checks.
- **LLM provider/model:** configurable. Fill in the provider and model used for the demo.
- **AI assistance:** significant parts of the code, tests and documentation were scaffolded with Claude (Anthropic) via Claude Code, then reviewed by the team.
