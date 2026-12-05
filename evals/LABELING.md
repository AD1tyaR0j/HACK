# Building the real test set

The development set (`golden.jsonl`) was written by the team while tuning the rules, so its score
is optimistic. The **real set** (`real.jsonl`) is the number to present: real client requests that
the rules were never tuned on.

## 1. Collect (20–30 requests)

- Ask freelancers, agency PMs and student teams for real messages they received (WhatsApp, email,
  Upwork). Get their permission and say how the text will be used.
- **Remove names, company names and anything identifying before sharing.** The import script also
  replaces emails, phone numbers and links, but it cannot spot names.
- Put them in a text file, one request per block, separated by a line with only `---`.

### Message to send (copy and adapt)

> Hi! We're building a free tool for freelancers that turns a client's project request into a clear brief.
> Could you share 2–3 real project requests you received from clients (WhatsApp, email, Upwork)?
> Please remove names, company names, phone numbers and anything private first. We only use the text,
> anonymised, to test our tool's accuracy for a hackathon. We won't publish it word for word, and we'll
> delete it on request. Thank you!

Keep a note of who agreed (not in the repo), so a request can be deleted if someone asks.

### Why not a public dataset?

We checked public datasets against the event rules (licences, privacy) on 2026-12-04:

- **Upwork job descriptions (ASOL-INC):** no longer accessible.
- **foyez/yake-500 and pake-2000:** no licence, so all rights reserved; using them breaks rule 5.
- **sziben/job_descriptions:** Apache-2.0, but these are employer job ads, not client project requests, so the fields don't apply.

None was both licensed and the right kind of text. Instead we generated a disclosed **synthetic set**
(`evals/synthetic.jsonl`, 40 requests from `openai/gpt-oss-120b` on Groq). Label it the same way:
`python scripts/label.py --set synthetic`, then `python scripts/eval.py --set synthetic --verbose`.

## 2. Import

```bash
python scripts/import_requests.py requests.txt --source interviews
```

## 3. Label by hand, without looking at the engine

```bash
python scripts/label.py --labeller yourname
```

| Label | When |
|---|---|
| confirmed | stated explicitly, with no hedge, and not as a question |
| unclear | mentioned but hedged (maybe, ideally), vague (modern, ASAP, cheap), a relative date (next Friday), or asked as a question |
| missing | not mentioned at all |

Best practice: two people label independently and agree on differences before committing.

### The rule for a whole field

A field is **confirmed** if at least one point in it is stated clearly (other points in it may be hedged),
**unclear** if it is only mentioned vaguely, hedged or as a question, and **missing** if it is not mentioned.

### Tricky cases (decide these the same way every time)

| Case | Label | Example from the synthetic set |
|---|---|---|
| Two options offered | Project type **unclear** | "a simple site or maybe an app" |
| One clear thing, extra things later | Project type **confirmed** | "need a website, maybe a mobile app later" |
| Client asks the freelancer for a price or timeline | **missing** (they gave nothing) | "Let me know cost and timeline" |
| Client only wants to discuss it (English or Hinglish) | **missing** | "Let's discuss budget", "budget aur timeline discuss kar lete hain" |
| Hinglish "soch raha hoon" (I'm thinking of), "agar possible ho" | **unclear** (a hedge, like "maybe") | "soch raha hoon ki booking system bhi ho" |
| "asap" about the reply, not the project | Deadline **missing** | "get back asap" |
| "asap", "quick", "soon" about the project | Deadline **unclear** | "Need it done quick" |
| Relative date | Deadline **unclear** | "within the next 4–5 weeks", "MVP in 6–8 weeks" |
| Budget word with no number | Budget **unclear** | "budget low", "budget is flexible", "thoda tight" |
| Budget with "around" or "approx" | Budget **unclear** | "around $2k–$3k" |
| Budget number with no hedge | Budget **confirmed** | "Budget is $3,000" |
| Style words only | Design **unclear** | "clean, modern", "simple", "trendy" |
| Named colours, reference sites, Figma | Design **confirmed** | "brand colors navy & orange" |
| Client asks you to recommend the tech | Platform **missing** | "what tech stack would you recommend?" |
| Client is torn between options | Platform **unclear** | "Shopify, WooCommerce or custom, not sure" |
| Client names the platform | Platform **confirmed** | "Use WordPress" |
| Client says they have the assets | Content **confirmed** | "We have a logo and some photos" |
| Assets mentioned, owner not stated | Content **unclear** | "some yummy photos" |
| Named pages | Pages **confirmed** | "Home page, service pages, schedule page" |
| Only "sections", or no page names | Pages **missing** | "a blog section" (counts as a feature) |
| Bulleted "what we have in mind" list | Counts as **stated**, unless a line says maybe, optional, not sure | |
| Approver | Only if someone is named to sign off, or a "done when…" is given | |


## 4. Measure, and never tune on it

```bash
python scripts/eval.py --set real --verbose
```

The `/eval` dashboard shows the real set next to the development set. If you change the rules to fix a
real-set miss, move that request into `golden.jsonl` (the development set) so the real set stays unseen.
