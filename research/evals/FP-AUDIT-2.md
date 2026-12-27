# FP-AUDIT-2 — out-of-sample audit of Standard-mode "false positives"

Scout, 2026-12-18. Follows FP-AUDIT.md (which was in-sample for the v2 guard) and
CRITIQUE-EXP-001-002.md. **Dev sets only.** No held-out set was opened. No product code changed.
This report holds numbers and abstract patterns only, with no document text.

## Question

When the Standard pipeline flags a span that gold does not label, how often is it real PII?
And does the H1 v2 guard keep every such real-PII span away from the verifier?

- The v2 guard is `research/h1/data.py: guarded()`, as `verifier2.py` uses it.
- `nameguard.nameish` is the extra name-shape guard (`verifier2.py --nameguard`).

The sets audited are dev_work, dev_work_hard, dev_finance_v2, dev_finance_hard and dev_payments_struct.
None of them was used to build the v2 guard rules.

## Method

- **Pipeline.** The Standard pipeline is rules plus the distilled model (`browser/models/redactd-small`), then `finalize()`.
  Findings were cached via `research/h1/cache_std.py`.
- **What counts as an FP.** A finalised span that overlaps no gold character.
- **Sample 1.** A uniform random sample of 80 FP spans per set (seed 20261220), 400 in total. This measures the overall (b) rate.
- **Sample 2.** A uniform random sample of 40 FP spans per set (seed 20261221), 200 in total.
  It is drawn only from spans that neither the v2 guard nor nameguard blocks, and excludes the sample-1 items.
  These are the only spans a verifier can drop, so this sample tests guard coverage directly.
- **Labels.** Same scheme as FP-AUDIT:
  - (a) true FP;
  - (b) real personal data that gold missed;
  - (c) boundary or fragment;
  - (d) ambiguous under the label policy (indirect or quasi-identifying, policy call).

  One labeller (the scout). Confidence intervals are Wilson 95%.
- **Reproduce.** `research/evals/fp-audit-2/` holds the sampling, stats and display scripts, the sample index files
  (doc id, offsets, type; no text) and the label files (index, category, pattern).
  Run `python3 research/evals/fp-audit-2/fp2_stats.py` (sample 1) or `... fp2_stats.py ung_` (sample 2).

## Population

| Set | FP spans | blocked by v2 | not blocked by v2 or name guard |
|---|---:|---:|---:|
| dev_work | 1,798 | 1,250 | 191 |
| dev_work_hard | 1,740 | 1,213 | 148 |
| dev_finance_v2 | 2,466 | 1,586 | 608 |
| dev_finance_hard | 2,453 | 1,881 | 304 |
| dev_payments_struct | 9,699 | 3,608 | 4,857 |
| **total** | **18,156** | 9,538 | **6,108** |

In dev_payments_struct, 4.9k of the unguarded spans are ISO 20022 XML tag names, typed DEMOGRAPHIC or SECRET.

## Result 1 — Sample 1: how many "FPs" are real PII? (80 per set)

| Set | (a) true FP | (b) real PII | (c) | (d) policy | est. (b) spans in set |
|---|---|---|---|---|---|
| dev_work | 57 (71% [61,80]) | **9 (11.2% [6.0,20.0])** | 0 | 14 (17.5% [10.7,27.3]) | 202 [108–360] |
| dev_work_hard | 73 (91% [83,96]) | 3 (3.8% [1.3,10.5]) | 1 | 3 (3.8% [1.3,10.5]) | 65 [22–182] |
| dev_finance_v2 | 63 (79% [69,86]) | 6 (7.5% [3.5,15.4]) | 0 | 11 (13.8% [7.9,23.0]) | 185 [86–380] |
| dev_finance_hard | 61 (76% [66,84]) | 1 (1.2% [0.2,6.7]) | 0 | 18 (22.5% [14.7,32.8]) | 31 [5–165] |
| dev_payments_struct | 74 (92.5% [85,96.5]) | 0 (0% [0,4.6]) | 0 | 6 (7.5% [3.5,15.4]) | 0 [0–444] |
| **pooled** | 328 (82.0% [77.9,85.5]) | **19 (4.8% [3.1,7.3])** | 1 | 52 (13.0% [10.1,16.7]) | |

**The (b) patterns:**

| Pattern | Sets | n | Type the model gave it |
|---|---|---:|---|
| Salary or compensation figure in a named person's HR, salary-table or 1099 row | work, work_hard, fin_hard | 10 | ADDRESS |
| Wage or income box on a named person's tax form | fin_v2 | 2 | ADDRESS |
| Phone extension of a named person, e.g. "x1234" | work | 3 | ADDRESS ×2, FIN_ID |
| **Card expiry (MM/YY) in a pipe-delimited card-dump row** | fin_v2 | 3 | **DATE** |
| Per-person record key at the start of a card-dump row | fin_v2 | 1 | FIN_ID |

**The (d) patterns**, all policy calls rather than clear misses:
- department, job level, employer or leave type of a named person;
- family relationship (son, spouse, joint holder);
- check, claim, loan-file, order, ACH-trace and transaction reference numbers;
- tax-withheld amounts;
- source-of-wealth facts;
- vehicle model;
- immigration status.

**Gold quality.**
- The (b) rate is highest in the plain synthetic sets: dev_work at 11% and dev_finance_v2 at 7.5%.
- It is lowest in the hard and structured sets.
- dev_work's precision is therefore understated by about 11% of its FPs (≈200 spans).
- Gold has no label for compensation, extensions or card expiry. That is a generator gap, not model noise.

## Result 2 — does the v2 guard block every real-PII item?

**No: 16 of 19.**

| Guard | (b) blocked | (a) true FPs blocked (guard cost) |
|---|---|---|
| v2 guard (`guarded`) | **16/19 (84% [62,95])** | 195/328 (59% [54,65]) |
| v2 + nameguard | 16/19 | 242/328 (74% [69,78]) |
| EXP-002 `lowrisk` droppable set | leaves 7/19 droppable | — |

**The 3 misses are all the card-expiry pattern.**
- The span is DATE and has no birth cue, so no guard clause fires.
- The same line does hold a NAME finding, but the "name on line" clause covers only ADDRESS, DEMOGRAPHIC, HEALTH and SECRET, not DATE.
- nameguard skips DATE by design.

**Census of this pattern.** I counted MM/YY DATE findings in pipe-delimited rows across all 9 dev sets:
- dev_finance_v2: **39 spans**. All 39 have no gold label, are unguarded and are lowrisk-droppable.
- eval_gretel_fin: 1 span after an "exp" label, also unlabelled and unguarded.
- None in the other sets.

**Why the metrics will not catch it.**
- DATE is in the indirect tier, so a verifier that drops these spans loses no measured direct recall.
- The current metrics would score that as a pure precision win.
- Under PCI DSS, expiry is cardholder data when stored with the card number.

**Fix for the H1 guard (research code only):** add DATE to the "name on line" clause, or add an expiry clause.
An expiry clause would be: an MM/YY value with an `exp|expiry|valid thru` label to its left, or a FIN_ID finding on the same line.

**The other 16 (b) items are blocked, but mostly by luck.**
- The model typed 12 of them ADDRESS.
- The guard catches them through the "non-DATE with a digit" clause.
- Nothing in the guard is about compensation.

Two weak points follow:
- **Partial spans.** In dev_work_hard the model often flags only the thousands part of a salary, e.g. "155" out of "155,000".
  Under the lowrisk rule (ADDRESS with fewer than 4 digits is droppable) 3 of these are droppable, and so is one cents fragment in dev_finance_hard.
  Only v2's digit clause keeps them.
- **Retyping.** A future model that retypes these spans DATE or ORG would lose the protection.

## Result 3 — what is left for the verifier

**Sample 2 found no real PII in the unguarded pool: 0 (b) in 200 [0, 1.9%], 0 (b) in 40 per set [0, 8.8%].**
- 189 items are (a) and 11 are (d): employer in a file path ×7, source of wealth ×3, immigration status ×1.
- Most of the pool is XML tag names, FY years, team, project and product names, and room names.

**Caveat.** Sample 2 happened to draw no card-expiry items. The census says they make up 39/608 = 6.4% of dev_finance_v2's unguarded pool.
- The chance of drawing none of them in 40 is about 7%.
- So the 0/200 bound holds only after the expiry gap is closed.
- With the expiry pattern blocked, the unguarded pool looks clean on these sets.

**Implication for H1.**
- After guarding, the droppable pool is 6.1k of the 18.2k FPs (34%), and 80% of that is dev_payments_struct XML tags.
- In the work and finance sets it is 1.25k spans.
- The verifier's realistic precision upside on these sets is that pool, not the 18k.
- XML tag names are better removed with a deterministic markup-aware rule than with a learned verifier.

## Recommendations

1. **H1 guard, research code:** close the card-expiry gap before any keep or kill decision.
   Re-run EXP-001 with the patched guard. Expected cost: 39 + 1 fewer droppable spans.
2. **Add a regression check:** "no MM/YY on a card line is dropped".
   The direct-recall metric cannot catch this pattern because DATE is indirect.
3. **Gold policy (owner call):** label compensation of a named person, phone extensions and card expiry in the synthetic generators.
   Alternatively, list them as explicitly out of scope. Until then dev_work's FP count overstates FPs by about 11%.
4. **Guard robustness:** the compensation (b) items depend on the model typing them ADDRESS.
   A type-agnostic "amount in a row that has a NAME finding" clause would make that protection deliberate.
   It needs a cost check: amounts are common true FPs in statements.
5. **Markup pass:** handle XML and EDIFACT tag names with a markup-aware rule.
   That covers about 80% of the unguarded pool, with no verifier needed.

## Limits

- One labeller, no second rater. The (b)/(d) line is a judgement.
- I applied FP-AUDIT's rule that a salary of a named person counts as (b).
- All five sets are synthetic. Rates on real documents may differ.
- A guarded span is only protected from the verifier; it is not proven correct.
