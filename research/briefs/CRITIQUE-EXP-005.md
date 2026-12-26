# Critique of EXP-005 (H13-a: hard-text rules and name variants), pre-registration

Scout, written before any EXP-005 arm was run. Critiques `research/experiments/EXP-005.md` at 86bc170 on `claude/research-exp-a`.
**Dev data only.** Numbers and short synthetic examples only.

## How I tested

The A1 rule code is not on the branch yet. I therefore wrote my own reading of the spec in `research/evals/h13-probes/a1.py`:

- NINO shape with the Presidio prefix exclusions, and a space or line wrap allowed anywhere in the digits;
- obfuscated email needing at least one spelled-out `at` or `dot`;
- 10–15 single digits separated by single spaces;
- the existing `ssn` and `card` shapes with line breaks allowed.

I ran it in two places:

1. **The 9 dev sets.** I counted hits that overlap a gold direct span ("TP") against those that don't.
2. **40 hand-written synthetic probes** in `research/evals/h13-probes/h13_probes.jsonl`. These cover prose and table shapes that the dev generators never produce; any hit on a negative probe is a false positive.

EXA's code may differ from my reading, so **re-run both checks on the real code before running any arm.**

## Headline

The FP guard as pre-registered is **blind**: dev has almost no negatives in these shapes. The literal card rule is the exception, and it is clearly harmful.

| Rule | Dev hits on gold direct | Dev hits on no gold | Negative probes hit |
|---|---:|---:|---:|
| `email_obfuscated` | 142 | 1 | 4 / 6 |
| `uk_nino` | 76 | 0 | **7 / 7** |
| `phone_spaced` | 25 | 0 | **6 / 6** |
| `ssn_wrapped` | 0 | 0 | 1 / 1 |
| `card_wrapped` | 5 (none is a card) | **25** | 0 / 3 (no Luhn pass; dev shows it happens) |

- On dev, NINO and spaced phone produce zero FPs only because the synthetic text never contains part numbers, order codes, Likert rows or count tables.
- The "FP/1k up ≤ 10%" bar on dev_work, dev_finance_v2, eval_gretel_fin and eval_nemotron_fin therefore passes **by construction**.
- It cannot detect these failure modes, and Rules-only mode has no model to soften them.

## 1. Spaced-phone FP risk (prose and tables)

**On dev it looks clean.** All 25 dev hits are real phones, and all have 10 or 11 digits.

**The probes show it is not.** Every probe below matches as a CONTACT span:
- a Likert row (`4 5 3 4 5 4 4 3 5 4`);
- a count table row;
- a `0 1 2 … 9` axis;
- a 0/1 matrix;
- a vote tally;
- a seat map.

Fixed-width and space-aligned tables of single digits are common in work documents. A NANP-validity check would not help, because a Likert row is a valid NANP shape.

**Mitigation, measured on dev:** require a phone cue (phone, tel, mobile, cell, call, text, WhatsApp, fax, contact, number, reach) in the 40 characters to the left. Or accept a leading `0` or `+` with 11 or more digits as the cue.
- This keeps 23 of 25 dev TPs and removes all 6 probe FPs.
- The 2 lost TPs need a check: either the model already catches them, or a table-header cue covers them.

Also require 10 or 11 digits, not 10–15. All dev TPs fit, and the 12–15-digit range only adds more table risk.

## 2. Wrap-tolerant rules

**`card_wrapped` as written is harmful, and I recommend dropping it from A1.** The existing `card` shape has no groups, so "a line break between groups" means a break between any two digits.

- **No real wrapped cards on dev.** All 5 dev hits that touch gold glue *different* values across a line break: a phone and a date, a tax id and an address, an SSN and an address, and IBAN pieces. They are then typed FIN_ID card.
- **25 hits on no gold at all**, all in eval_gretel_fin:
  - 21 are a column of 9-digit ids, one per line, where two consecutive lines pass Luhn by chance (about 1 in 10).
  - 4 are a 17+2 split.
- **Downstream cost.** Rule spans are "protected" in the H1 guard and never verifier-droppable, so these errors would stick.

If a wrapped-card rule is wanted, allow a wrap only after a complete group of 4 digits, and require 15 or 16 digits plus Luhn.
- That removes 24 of the 25 FPs.
- It loses nothing real, since none of the 5 "TPs" is a card.

**`ssn_wrapped`** wraps only at the dashes, so its risk is low. But it has 0 dev hits either way, so there is **no evidence it helps**. It matches a build-number probe (`123-45-⏎6789`). Keep it only if it moves a per-form count.

**`uk_nino` wrap and spacing "anywhere inside the digits"** lets a pair boundary fall across two table cells, or across a soft-wrapped line and the next line's start. Two probes show this:
- `Total HR 12⏎   34 56 D items`
- `Section JK 12 34⏎56 C. Contents`

**Indentation.** The `[ \t]*\n[ \t]*` part also lets a wrap continue into a following indented column.

## 3. NINO false matches

- **7 of 7 probes match.** They are a part number, a spaced order reference, a bay code, a lot number, a gate code and the two wrap cases above.
- **The exclusions don't help.** The Presidio prefix exclusions remove about 44% of two-letter prefixes (380 of 676 remain), and the final A–D letter cuts only another factor of about 6.5.
- **Narrowing costs too much recall on this generator:**
  - A NI cue in the 40 characters to the left (NI, NINO, national insurance) keeps only 20 of 76 dev TPs. Most NINOs sit in table columns whose header is far away.
  - Requiring pair-aligned spacing keeps only 25 of 76, because the generator wraps inside a pair.
  - A soft-wrap test (the line before the break near the document's maximum width) keeps 32 of 51 wrapped TPs.

  None of these narrowings is cheap.
- **What I recommend:**
  - Allow the bare, unwrapped shape only when it is uppercase and stands alone. Treat a wrapped shape as a match only with a cue in the line or in the column header (`NI`, `NI / SSN`).
  - Report how many dev TPs that loses.
  - Keep a no-cue variant as a separate arm, so the FP and recall trade-off is visible instead of averaged into A1.
- **Also:**
  - Confirm the rule is case-sensitive. An `i` flag would match ordinary words followed by digits.
  - HMRC's own documented example, `QQ 12 34 56 C`, is excluded by the Q rule. That is correct, but fixture authors should not use it as a positive.

## 4. Obfuscated email

- **Dev:** 142 TPs and 1 FP (in eval_gretel_fin, prose of the form "word at host.tld").
- **The real risk is a plain `at` with a real dot.** Four probes match:
  - `available at docs.example.com`
  - `up at Amazon.com`
  - `in at portal.acme.io`
  - `look at this dot com`
- **Mitigations, measured on dev:**
  - Requiring brackets, or both `at` and `dot` spelled out, keeps 104 of 142 TPs. Too costly.
  - Rejecting a local part that is a common English function word or verb keeps 140 of 142 TPs, and removes the dev FP and those probe hits.

  I recommend the second, with the word list kept in `lexicon.py` so the browser gets it through the rules export.

## 5. A2 dotted initials and A3 nickname prefixes

Dev measures nothing here either: 0 hits outside gold, because generated names never collide with ordinary tokens.

**A2:** dotted forms such as `U.S.`, `N.V.` and `S.A.` appear in 22, 13 and 5 dev docs. A doc with a name like "Uma Singh" would propagate `U.S.` as NAME. The probes include this case.
- Add a stoplist of dotted abbreviations to variant propagation: U.S., U.K., E.U., N.V., S.A., A.G., P.O., I.D., A.M., P.M., D.C., N.Y., L.A., Q.A., H.R.

**A3:** `COMMON_WORD_NAMES` does not contain the month and weekday abbreviations (Jan, Mar, Apr, Jun, Aug, Sep, Oct, Dec, Mon, Sat, Sun, Fri), nor Rob or Don.
- These are proper prefixes of first names, and the generator uses at least Octavia.
- Example: `Octavia Reyes will present on 3 Oct.` would redact "Oct" as NAME, and dates are everywhere.
- **Fix before running A3:** exclude those abbreviations, and any token directly next to a day number or year.

## 6. Is arm selection honest?

Mostly yes. The ceilings are published before the run, and the forms that motivated the arms are stated. Five things need fixing before any arm runs.

1. **The KILL bar is ambiguous.** "KILL if the doc-level gain is < 3 pt" does not say on which set.
   - The A4 ceiling on dev_finance_hard is +3.0, exactly the bar.
   - State it now: for example, "on dev_work_hard", or "on both".
2. **"If none meets the bar, A4 is reported as best" picks the union, whatever each part is worth.**
   - A3 has the most FP risk and the least gain (ceiling +1.5 on work_hard; no finance ceiling is given).
   - Pre-register an ablation rule instead: freeze A4 minus any component whose removal costs no doc on either primary set, or that fails a probe bar.
   - A4−A3 and A4−A2 cost two more runs.
3. **A5 (standalone initials) "only with supervisor approval" after seeing the A1–A4 results is a forking path.**
   - If A5 might ever be run, pre-register its exact pattern and bars now.
   - It needs its own probe set: "the DPO", "HR", "IT", "PM", "QA" and "CC" are capitalised short tokens that the model already flags as names (FP-AUDIT-2).
4. **Add a per-rule precision bar and the probe set to the FP guard.**
   - Suggested bar: rule-level precision ≥ 95% on all 9 dev sets.
   - Each negative probe hit should be either fixed or explicitly accepted in the pre-registration.
   - Add dev_payments_struct, dev_nemotron_fin_structured and dev_nemotron_med to the FP guard sets. They contain tables and structured digits, and the NINO rule already hits 5 TPs in dev_payments_struct.
5. **The held-out twin shares the generator.** It cannot show overfitting to the generator's wrap positions and spacing styles.
   - Treat a held-out pass as necessary, not sufficient.
   - Add a synthetic perturbation check on dev: same values, different wrap columns, dash- or dot-spaced phones, NINO without spaces.

## 7. Parity and implementation notes

- **Use `[ \t]` and `\n` explicitly, not `\s`.** Python `\s` matches `\x1c`–`\x1f` and `\x85`; JS `\s` does not. `tests/test_rule_parity.py` already has a `\x1c` case, so an `\s` in the AT/DOT alternations will fail parity or diverge silently.
- **Keep email as one span.** The pre-registration does this. Check that `close_leaks` and propagation do not re-split "at"/"dot" into NAME and CONTACT pieces; B11 saw that split.
- **Add the probe file to the parity fixtures**, so both engines are tested on the same negatives.

## Summary of requested pre-run changes

1. Drop `card_wrapped`, or limit wraps to 4-digit group boundaries with 15–16 digits and Luhn.
2. `phone_spaced`: require 10–11 digits and a left-context cue.
3. `uk_nino`: uppercase only, wraps only with a cue, and a separate no-cue variant arm.
4. Email: add a function-word stoplist for the local part when the dot is real.
5. A2: add a dotted-abbreviation stoplist. A3: exclude month and weekday abbreviations.
6. Name the set the KILL bar applies to.
7. Freeze by ablation, not "A4 by default".
8. Pre-register A5 now or never.
9. Add per-rule precision, the probe set and the 3 extra dev sets to the FP guard.

Scripts and the probe file are in `research/evals/h13-probes/`. Reproduce the dev table with `python3 research/evals/h13-probes/fp.py`.
