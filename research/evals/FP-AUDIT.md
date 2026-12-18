# FP label audit (gate for H1) · 2026-12-18 · Scout

**Question.** Of the spans redactd's Standard mode marks on the DEV sets but that overlap no gold span, how many are
true false positives, and how many are real personal data the gold missed? If the share of missed real data is high, a
verifier (H1) trained to remove "false positives" would learn to leak.

**Setup.** Standard mode = rules + `redactd-small` (fetched with `scripts/fetch_models.sh`, ONNX sha256 `9be01657…`),
`DISTILLED_DIR=browser/models/redactd-small OPENMED_DIR="" REDACTD_STANDARD=distilled`, default sensitivity, the
shipped `Pipeline.detect` (finalize included). DEV sets only: `eval_gretel_fin` (200 docs), `eval_nemotron_fin`
(300), `dev_nemotron_fin_structured` (200). A false-positive (FP) span is a final span with **zero character overlap**
with any gold span. For each set, a seeded random sample of 150 FP spans (seed 20261218) was classified by reading
±55–70 characters of context:

- (a) true FP: not personal data;
- (b) real personal data the gold missed;
- (c) boundary or partial issue;
- (d) ambiguous under the label policy: personal-ish but not clearly an identifier in redactd's taxonomy.

One annotator (Scout), no second pass; read the (b)/(d) split with that in mind. No document text or values are
reproduced here.

**Data-hygiene finding.** `eval_nemotron_fin` has 2 duplicated document ids (298 unique of 300) and
`dev_nemotron_fin_structured` has 1 (199 of 200). Anything that joins predictions to documents by id silently pairs
the wrong text and gold. My first pass did, and it produced 5 fake mid-word spans. The audit below aligns by line
order. The 6 sample items from duplicated-id documents were dropped and replaced by random draws (seed 20261219). I did
not check whether any `bench/` tool joins by id: **data engineer, please make ids unique.**

## Results

FP spans in each set: Gretel 2,340 of 3,384 final spans (69 %); Nemotron 492; structured 448.

| Set | (a) true FP | (b) real PII missed by gold | (c) boundary | (d) ambiguous | Est. (b) spans in whole set |
|---|---:|---:|---:|---:|---:|
| eval_gretel_fin | 118 (78.7 %, CI 71.4–84.5) | **11 (7.3 %, CI 4.1–12.7)** | 0 (CI 0–2.5) | 21 (14.0 %, CI 9.3–20.5) | ~172 |
| eval_nemotron_fin | 138 (92.0 %, CI 86.5–95.4) | 6 (4.0 %, CI 1.8–8.5) | 0 | 6 (4.0 %, CI 1.8–8.5) | ~20 |
| dev_nemotron_fin_structured | 132 (88.0 %, CI 81.8–92.3) | 4 (2.7 %, CI 1.0–6.7) | 0 | 14 (9.3 %, CI 5.6–15.1) | ~12 |
| **Pooled (450)** | 388 (86.2 %) | **21 (4.7 %, CI 3.1–7.0)** | 0 (CI 0–0.8) | 41 (9.1 %, CI 6.8–12.1) | |

CIs are 95 % Wilson intervals.

**By origin** (a / b / d):

| Origin | Gretel | Nemotron | Structured |
|---|---|---|---|
| model-only | 89 / 9 / 11 | 127 / 4 / 5 | 102 / 3 / 14 |
| rule-backed | 12 / 2 / 10 | 2 / 2 / 1 | 25 / 1 / 0 |
| propagated | 17 / 0 / 0 | 9 / 0 / 0 | 5 / 0 / 0 |

**Where the true FPs are.** DEMOGRAPHIC dominates: 53 of 118 (a) on Gretel, 98 of 138 on Nemotron and 67 of 132 on
structured. These are generic role nouns (applicant, patient, grantor), topic words and section headings. Next come ORG
(product, fund and account-type names; 35 on structured), ADDRESS (fragments of amounts, market or region words), SECRET
(words such as "cookie", "card", "API key" next to the real value) and template placeholders in square brackets.
Propagated spans were never real PII in the sample.

## The 10 most common (b) patterns (abstract)
1. Age of a named person, as a bare number or "N year old" phrase in a person's row or sentence: 3
2. Salary or compensation amount of a named person, in an HR-style table row or sentence: 3
3. Insurance policy or claim number attached to a named person or customer: 3
4. City of residence or work of a named person, including a table cell next to a name: 2
5. National ID number in an unusual format (spaced or dotted) that gold did not label; our span covered only part
   of it: 2
6. A person's surname used alone as a defined party name in a contract: 1
7. A person's first name used alone, after the gold labelled only the full name: 1
8. Account number in a payment-message party field, or after "Account:" in a log line: 2 (two variants)
9. Health or diagnosis code of a named patient: 1
10. Credential value (token or cookie value) and an SSN after an explicit label, neither labelled in gold: 2

The remaining (b) item was a person's name in a customer table row that was not labelled.

## The (d) patterns, for the label policy
Structured reference values tied to a person's transaction (ticket, lock, affidavit or transaction ids): 11.
Transaction or statement dates in a personal account: 9. Job title or department of a named person: 6.
Health measurements in a patient record (height, weight, blood pressure) or a health fact about the writer: 6. Financial or employment attributes
(credit score, account-opening year, benefit status, reason for leaving): 6. Other: 3.

## What this means
- **H1 gate.** The pooled (b) rate is 4.7 % (CI 3.1–7.0), below the 10 % line I proposed in the critique. **On Gretel the
  CI's upper end (12.7 %) crosses it**, and Gretel holds about 71 % of all dev FP spans. Suggested decision: H1 may
  proceed, but (1) score it on Nemotron dev plus structured, with Gretel as a secondary set; and (2) add a
  "never un-redact" guard for the (b) shapes: numbers inside a row or sentence that contains a gold-type name (age,
  salary), FIN_ID/GOV_ID-shaped values, policy/claim/account numbers, and credential values after a label.
- **(b) is invisible to recall.** About 200 real-PII spans across dev are absent from gold, so any change that
  un-redacts them reads as a precision win. Adding the (b) shapes to `bench/gold_policy.py`'s policy view (as extra
  gold) would make such leaks measurable.
- **Work pack.** Salary, age, city and job title of named employees in tables are exactly the work pack's targets
  (H9), and the current gold under-labels them. A work dev set needs its own label policy for these, decided up front
  (owner's call for (d): job titles, transaction dates, health measurements).
- **H1 target.** True FPs are mostly DEMOGRAPHIC generic nouns from the distilled model. A verifier restricted to
  model-only DEMOGRAPHIC and ORG spans would cover most of (a) and few of (b): 2 of 11 Gretel (b) items were
  DEMOGRAPHIC; none were ORG.

## Reproduce
Scripts are in the Scout scratchpad, not committed: run Standard mode over the dev sets and save offsets; sample with
the seeds above; show context. Label files hold one code and an abstract pattern per item. The numbers above come from
those files alone.
