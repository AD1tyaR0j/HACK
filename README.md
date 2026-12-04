# Scopelight

[![CI](https://github.com/AD1tyaR0j/HACK/actions/workflows/ci.yml/badge.svg)](https://github.com/AD1tyaR0j/HACK/actions/workflows/ci.yml)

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

Optional AI assist (and the AI agent's model planner) works with any OpenAI-compatible provider. Pick a preset with `LLM_PROVIDER` and give it a key:

| `LLM_PROVIDER` | Default model | Key |
|---|---|---|
| `groq` (tested live, free tier) | `openai/gpt-oss-120b` | console.groq.com |
| `gemini` (free tier) | `gemini-2.5-flash` | aistudio.google.com |
| `openai` | `gpt-4o-mini` | platform.openai.com |
| `openrouter` | `meta-llama/llama-3.3-70b-instruct` | openrouter.ai |
| `anthropic` | `claude-haiku-5-5` | console.anthropic.com |
| `ollama` (local, offline) | `llama3.1` | none: run `ollama pull llama3.1` |

```bash
export LLM_PROVIDER=groq LLM_API_KEY=your_key
```

`LLM_MODEL` and `LLM_BASE_URL` override the preset. Model names change, so check your provider's list. `/api/health` reports the provider and model in use (never the key).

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
| `POST` | `/api/agent` | `{"text", "goal", "reply"?, "questions"?, "use_llm"}` | `{steps, answer, mode, warnings, review}` |
| `GET` | `/api/eval` | — | golden-set metrics, per-field accuracy, confusion matrix, disagreements |
| `GET` | `/api/health` | — | `{"ok": true, "version", "llm_available": bool}` |

`POST /api/*` is rate-limited per client IP (`RATE_LIMIT_PER_MIN`, default 60; HTTP 429 with `Retry-After`).

Interactive docs are at `/api/docs`.

```bash
curl -s localhost:8000/api/review -H 'content-type: application/json' -d '{"text":"Build a modern website quickly"}'
```

## AI intake agent

The **Agent** tab answers a goal about the request, e.g. "Is this ready to quote?", "What are the scope risks?", "Draft a formal email", "Why is the deadline unclear?". It plans and calls six tools and shows each call as a trace (tool, arguments, result, time):

| Tool | Does |
|---|---|
| `review_request` | labels all 11 fields |
| `check_readiness` | ready to quote only if type, pages, features, approver and deadline are confirmed |
| `list_scope_risks` | a risk per open field, with severity and the client's words |
| `explain_field` | one field's status, with quotes and reasons |
| `draft_client_message` | friendly or formal message built only from the open questions |
| `apply_client_reply` | applies the client's reply and reports what changed |

- **Planner modes:** without an API key a deterministic planner chooses the tools, so it works offline. With `LLM_API_KEY` set and AI assist on, an OpenAI-compatible model plans via function calling (max 6 steps).
- **Guarded like the rest of Scopelight:** the model may only orchestrate tools. Its final answer is checked, and any quote, date or amount not found in the request or a tool result causes the answer to be replaced with a verified summary built from the tool results. The model can't apply a reply the user didn't give. Errors and timeouts fall back to the planner.

## Workspace extras

- **Guided demo:** "▶ Guided demo" (or `/app?demo=1`) plays the whole story in 7 captioned steps: vague request → review → evidence → questions → client reply → agent. Esc exits.
- **Export:** the brief as `.md`, PDF (print dialog) or Word (`.doc`).
- **Share link:** copies `/app#r=…` with the request compressed into the URL fragment. Fragments aren't sent to the server, so nothing is stored, but the link itself contains the request.
- **History:** the last 8 reviews, kept only in this browser (`localStorage`), with a clear button.
- **Voice input:** a mic button where the browser supports the Web Speech API. The browser's speech service may process the audio.
- **Accuracy dashboard:** `/eval` shows the golden-set metrics live: tiles, accuracy by field, confusion matrix and disagreements.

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

There are 66 tests. They cover the verifier, hedges, negation, dates, budget, the PS example, prompt injection, edge inputs (empty, 20k chars, Hinglish, bullets, two projects), LLM timeout and malformed-JSON fallback, invented, paraphrased and upgraded LLM claims, the reply loop, the agent (routing, grounded answers, a fake model that invents facts or calls unknown tools, step limit, fallback), rate limiting and the API.

**CI** (`.github/workflows/ci.yml`) runs the tests and `scripts/eval.py --strict` on every push (the build fails if any metric misses its target, and the metrics land in the job summary). It also builds the Docker image and smoke-tests the running container.

**Datasets.** No external dataset is used.
- `evals/golden.jsonl`, the **dev set**: 25 requests written and hand-labelled by the team, used for tuning and regression checks.
- `evals/synthetic.jsonl`, the **synthetic set**: 40 client requests written by `openai/gpt-oss-120b` (Groq) from a persona × channel × style matrix with `scripts/generate_synthetic.py`. The generator never sees our fields or word lists, and the rules are never tuned on it. Labels are AI-assisted, following the rules in `evals/LABELING.md`, and should be spot-checked by the team. **Disclosed as AI-generated; it is not user data.**

**Unseen synthetic set results (v0.7.2):** grounding 100%, invented facts 0, field accuracy **80.5%**, missing recall **89.7%**, confirmed precision **64.1%**. The last three are below target. The main causes: "X or maybe Y" project types, "let me know the timeline" read as a deadline, unrecognised page names ("homepage", "landing page"), and tech words inside questions read as a confirmed platform. The safety guarantees held; the engine over-confirms on unseen phrasing.
- `evals/real.jsonl`, the **real set**: anonymised real client requests, never used for tuning. This is the accuracy to present. Build it with `scripts/import_requests.py` (which also scrubs emails, phones and links) and `scripts/label.py`. See [`evals/LABELING.md`](evals/LABELING.md).

`python scripts/eval.py --set real` scores the real set, and `/eval` shows both sets.

**Dev set results** (25 requests, 275 labels):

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
app/engine/agent.py      intake agent: tools, planner, LLM tool-calling loop, answer check
app/engine/evaluate.py   golden-set metrics (CLI, /api/eval, CI)
app/static/              landing.html (/), app.html (/app), eval.html (/eval), app.js, app-extras.js,
                         scene3d.js, models3d.js, fx.js, theme.js, styles.css, icons (no build step)
.github/workflows/ci.yml tests + eval gate + Docker smoke test
render.yaml              one-click Render deploy
tests/  evals/golden.jsonl  scripts/eval.py
```

## Deploy

**Render (recommended, free plan):** in the Render dashboard choose **New → Blueprint**, pick this repository, and confirm. `render.yaml` builds the Dockerfile, health-checks `/api/health` and sets `TRUST_PROXY=1` and the rate limit. To turn on AI assist and the AI agent, add `LLM_API_KEY` in the service's Environment tab. Never commit keys.

**Anywhere with Docker** (Railway, Fly.io, a VM):

```bash
docker build -t scopelight .
```

```bash
docker run -p 8000:8000 -e TRUST_PROXY=1 -e LLM_API_KEY=... scopelight
```

The container honours `$PORT`, has a `HEALTHCHECK`, runs as a non-root user, and is stateless with no database. The rate limiter is in memory, so it's per instance. Use a shared store if you scale out.

## Responsible design

- **Privacy:** nothing is stored on the server. With AI assist on, the request is sent to the configured provider, and the UI says so. History stays in the user's browser; share links carry the text in the URL fragment, and the UI warns about this.
- **Security:** per-IP rate limiting on the API, 20k-char input limit, request treated as data, secrets only via env vars, 20 s LLM timeout, CORS off unless `CORS_ORIGINS` is set, `nosniff` and `no-store` headers.
- **Human oversight:** every output is a draft. The tool never contacts the client.
- **Accessibility:** status is shown as text labels as well as colour, tabs are keyboard-navigable (arrow keys), results are `aria-live`, focus is visible, reduced motion is respected, and light and dark themes are supported.
- **Limitations:** the rules are English-first, with a few Hinglish words. Sarcasm and implied requirements are missed. Features outside the lexicon need AI assist or lexicon growth. "user-friendly"/"simple" flag design as Unclear even when used about a feature.

## Disclosure

- **Libraries:** FastAPI, Pydantic, httpx, Uvicorn, pytest, Three.js r160 (MIT, bundled with its licence in `app/static/vendor/`). Playwright was used for local UI checks.
- **LLM provider/model:** configurable. Fill in the provider and model used for the demo.
- **AI assistance:** significant parts of the code, tests and documentation were scaffolded with Claude (Anthropic) via Claude Code, then reviewed by the team.
