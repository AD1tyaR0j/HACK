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
