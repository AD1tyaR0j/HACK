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

## 4. Measure, and never tune on it

```bash
python scripts/eval.py --set real --verbose
```

The `/eval` dashboard shows the real set next to the development set. If you change the rules to fix a
real-set miss, move that request into `golden.jsonl` (the development set) so the real set stays unseen.
