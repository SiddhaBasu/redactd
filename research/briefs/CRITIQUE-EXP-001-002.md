# Critique of EXP-001 (H1 verifier) and EXP-002 (H6 conformal)

**Reviewer:** Scout, independent of EXA. **Status:** research only. No product code was changed and no held-out data was used.

**What I did:**
- Read `research/experiments/EXP-001.md` and `EXP-002.md`, `research/h1/{data,verifier,verifier2,nameguard,analyze,xenc}.py`, `research/h6/conformal.py`, and every EXP-001/002 row in `research/results.jsonl`.
- Rebuilt the Standard-mode cache on the 9 dev sets with `research/h1/cache_std.py`. It reproduces the v2 run: 46,410 findings, 13,165 candidates, and primary AUC 0.9928 from the saved `research/h1/oof/v2_lgbm.npy`.
- Ran two new checks: a value-leakage test on those out-of-fold scores, and the guard against my FP-audit sample.

All numbers below are counts or rates; no document text.

## Summary

1. **Leakage is real and large.**
   - 75% of primary candidates have their exact value string in the training folds.
   - For those, the training folds' majority label alone predicts the test label 96.5% of the time.
   - On values the model has never seen, it drops 3.5× more true findings at the operating point.
   - Leave-one-set-out, the only transfer test, fails the direct bar by about 3×.
2. **The operating point is chosen honestly within a run** (nested inner CV), but not across runs. In addition, the pooled-primary bar hides per-set violations, and under the v2 guard the KEEP bar is out of reach regardless of verifier quality.
3. **The v2 guard covers all 21 real-PII items in my audit sample.** But it was designed from those items, so this is in-sample. It also blocks 40% of the true FPs.
4. **EXP-002 does not use the guard.** Its "lowrisk" droppable set leaves **11 of the 21 real-PII audit items droppable**. Its numbers come from the v1 protocol (900 docs, commit 57e8dce) and cannot support an H6 verdict until rerun on v2.

## 1. Leakage

### 1a. Value and template memorisation across document folds (measured)

I used the saved v2 LightGBM out-of-fold scores (5-fold `GroupKFold` by document, guard on). For each test-fold candidate I asked whether the same value (lower-cased) appears among the training-fold candidates.

| Primary candidates | n | Share | FP rate | AUC |
|---|---:|---:|---:|---:|
| Value seen in training folds | 3,726 | 75.4% | 69.1% | 0.997 |
| Value never seen | 1,217 | 24.6% | 41.7% | 0.977 |
| Left-context (last 3 tokens) seen | 3,574 | 72.3% | 62.3% | 0.997 |
| Left-context never seen | 1,369 | 27.7% | 62.5% | 0.978 |

**At the honest median cut-off (0.03):**

| Candidates | FPs dropped | True findings dropped |
|---|---:|---:|
| Seen values | 85.3% | 0.52% |
| Unseen values | 74.6% | **1.83%** |

**Share of candidates whose value appears in other documents, by set:**
- 76–98% on the synthetic sets: `dev_work` 0.91, `dev_finance_v2` 0.91, `dev_work_hard` 0.80, `dev_finance_hard` 0.76, `dev_payments_struct` 0.98.
- 29–37% on Gretel and Nemotron finance.

**Reading:**
- A "this exact string was an FP elsewhere" lookup explains most of the dev performance. The `V:` value tokens, `SH=` shape and `n_occ` features give the model that lookup.
- Real traffic will look like the unseen rows, or worse: TP loss per candidate is about 3.5× higher.
- The pooled-primary result (0.02 pt direct lost) is therefore optimistic for deployment. It is dominated by synthetic sets whose value pools repeat across documents.

### 1b. Set-level transfer (from EXA's own `--split set` run)

| v2 LightGBM | FP removed | Direct lost | Indirect lost | Direct mentions lost |
|---|---:|---:|---:|---:|
| 5-fold by doc | 26.4% | 0.02 pt | 0.10 pt | 2 |
| Leave-one-set-out | 20.6% | **0.28 pt** | **0.31 pt** | **34** |

**Per set, leave-one-set-out:**
- `dev_work_hard` loses 0.90 pt direct (about 26 mentions), **even though its sibling `dev_work` was in training**.
- Gretel loses 0.58 pt direct and 3.54 pt indirect.
- `dev_nemotron_fin_structured` loses 2.15 pt indirect.

The set split is also optimistic: sibling sets share generator code and value pools (`data/tools/synth_common.py`). So no run in the ledger measures transfer to a truly new source.

### 1c. EXP-002 inherits the scores' leakage

The conformal split is 50/50 by document on top of out-of-fold scores from the same documents. Each calibration document's score came from a model trained on some of the test documents, and vice versa. Formally, CRC/LTT need a score function fixed before calibration. The clean protocol is three-way: train the verifier on A, calibrate on B, test on C, with B and C from different generators where possible. EXA's critique 3 (exchangeability) is right; the value-overlap numbers above show how far from "new traffic" a random dev split is.

## 2. Is the operating-point choice honest?

**Within one run: yes.** In `verifier2.py`:
- each outer fold's cut-off is picked by inner 4-fold CV on that fold's training documents, with half the budget, and only on primary documents;
- the outer fold is then scored at that cut-off;
- the oracle number (30.4%) is reported separately from the honest one (26.4%).

Good practice. Three caveats:

1. **Model mismatch.** The inner models are trained on about 64% of the data, while the cut-off is applied to the outer model trained on 80%. LightGBM probabilities are not calibrated across training sizes. Picked cut-offs: 0.02–0.04 honest vs 0.125 oracle. This is conservative here, but not guaranteed to be.
2. **Selection across runs.** The ledger has v1 rows for lowrisk / indirect / all types and v2 rows for logreg / lgbm / twofeat, policy on and off, guard on and off, and name-guard. All are read on the same dev data. Whichever configuration is promoted was chosen on dev after seeing its honest number. Freeze one configuration before the next run, and treat the rest as exploration.
3. **Pooled-primary bar hides per-set breaches.** Even with the document split:
   - `dev_nemotron_fin_structured`, a primary set, loses **0.99 pt indirect** (bar 0.3);
   - Gretel loses 0.44 pt direct and 1.91 pt indirect (secondary);
   - medical loses 1.01 pt indirect (secondary).

   The bar is met only because the large synthetic sets lose zero. I suggest a per-set cap of at most 0.3 pt direct on any primary set, alongside the pooled bar.

**The KEEP bar is unreachable under the v2 guard.**
- Removing every candidate FP (the guard ceiling) removes 32.3% of primary FP spans, below the 40% KEEP bar.
- The honest 26.4% sits between KILL (20%) and KEEP (40%) by construction.
- So the verdict is decided by the guard, not by the verifier. That is fine if the owner accepts it.
- If the ledger wants a verifier-quality bar, state it relative to the guard-eligible pool: 26.4 / 32.3 = 82% of what the guard allows.

**The guard-off run (68% removed at 0.04 pt direct) is not evidence that the guard is unnecessary.** The direct-recall metric cannot see real PII that gold missed. That is exactly what the guard is for.

## 3. Does the never-un-redact guard cover the FP-AUDIT real-PII shapes?

I re-located the 450 final audit items using the audit-time Standard findings, and called `data.guarded()` with each item's own document findings.

| Audit category | Items | Guarded (v2) | Guarded (v2 + name-guard) | Droppable under EXP-002's "lowrisk" |
|---|---:|---:|---:|---:|
| (a) true FP | 388 | 154 (40%) | 273 (70%) | 320 |
| **(b) real PII missed by gold** | **21** | **21 (100%)** | 21 | **11** |
| (d) ambiguous | 41 | 31 | 35 | 20 |

**The 11 (b) items that EXP-002 may drop:**

| Typed as | Pattern | Count |
|---|---|---:|
| ADDRESS | city of a named person | 2 |
| ADDRESS | national ID, unlabelled, partial hit | 2 |
| DEMOGRAPHIC | age of a named person | 3 |
| DEMOGRAPHIC | salary of a named person | 2 |
| DEMOGRAPHIC | policy number | 2 |

**Caveats on the 100%:**
- **It is in-sample.** The guard's rules (digit-bearing values, credential/ID label on the left, names on the same line, DOB cue) were written from these 21 items. An out-of-sample check needs a fresh FP sample: new seed, and sets the audit did not cover (`dev_work_hard`, `dev_finance_hard`, medical). Label (b) on it before trusting the guard.
- **Two direct coarse types are not in `NEVER_TYPES`: ADDRESS and SECRET.**
  - A street address with no digits ("Flat C, Rose Court"), or a password with no digits and no label on its left, is droppable.
  - No (b) item had that shape, but both are direct tier.
  - Adding `ADDRESS` with a street-word check, and `SECRET` outright, costs little: SECRET true FPs are about 10 of 388 in the sample.
- **DATE is guarded only after a birth cue within 64 characters on the same line.** A DOB in a table column headed "DOB" several lines up is not covered. In tables, a column-header-aware check is needed.
- **The name-guard nearly doubles the share of true FPs blocked (40% → 70%) without adding (b) coverage in this sample.** It is aimed at the hard-set name variants, which are a recall problem (H13), not a verifier problem. Keep it, but measure it separately.

## 4. EXP-002 specifics

The recorded rows (commit 57e8dce, 900 docs, logreg OOF, policy on, lowrisk):

| α_d / α_i | CRC holds (doc-mean) | CRC holds (pooled) | CRC FP removed | LTT holds | LTT FP removed | LTT pooled direct loss |
|---|---:|---:|---:|---:|---:|---:|
| 0.005 / 0.01 | 18/20 | 12/20 | 41.9% | no valid cut-off | — | — |
| 0.01 / 0.02 | 11/20 | 5/20 | 59.1% | 20/20 | 27.5% | 0.096 pt |
| 0.02 / 0.04 | 12/20 | 4/20 | 65.6% | 20/20 (19 pooled) | 55.6% | 0.43 pt |

- **CRC behaves as EXA predicted** (an expectation bound fails about half the time at the edge). LTT is the right tool for "19/20".
- **The guaranteed quantity is the per-document mean loss, not the pooled entity loss that H1 uses.** One lost direct entity in a median document (4 caught direct entities) is a per-document loss of 0.25. Also, 194 of 900 documents have no caught indirect entity; they contribute zero loss and dilute the indirect average by about 22%. The 0.096 pt pooled figure at α_d = 0.01 is a coincidence of this data, not a guaranteed property.
- **Rerun before any verdict:**
  - v2 data (9 sets, primary/secondary);
  - the v2 guard as the droppable set (`data.guarded`), not "lowrisk";
  - v2 out-of-fold scores;
  - ideally the three-way split from 1c;
  - report the guarantee for the pooled loss too, by bounding entity-level loss with documents as the unit and an entity-weighted LTT, or by stating plainly that only the per-document mean is controlled.

## 5. Recommendations, in order

1. **H6:** rerun EXP-002 on protocol v2 with the v2 guard. Until then, no H6 verdict can be drawn from the existing rows.
2. **H1:** add a value-disjoint view.
   - Report honest metrics on test candidates whose value is unseen (as in 1a), and run the planned no-lexical ablation: drop `V:`, `SH=`, `n_occ*` and `doc_len`. It is not in `results.jsonl` yet.
   - Treat leave-one-set-out (0.28 pt direct) as the deployment estimate. On that estimate the current verifier fails the direct bar.
3. **Bars:** add a per-primary-set cap. Restate KEEP relative to the guard ceiling, or accept that H1 under the guard lands between KILL and KEEP by construction. That is the owner's call.
4. **Guard:** add ADDRESS (street-word) and SECRET to never-drop. Add a table-header DOB check. Validate on a fresh, out-of-sample FP audit of the hard sets before any product use.
5. **Freeze one configuration** (model, features, guard, policy) before the next run, and log the rest as exploration.

## Reproduction

- Cache: `DISTILLED_DIR=browser/models/redactd-small GLINER_DIR=browser/models/gliner OPENMED_DIR="" REDACTD_STANDARD=distilled python research/h1/cache_std.py <9 dev sets>`
- Leakage test: a scratch script (not committed) loading `data.load("standard", data.DEV)` and `research/h1/oof/v2_lgbm.npy`. It uses the same `GroupKFold(5)` by document as `verifier2.py`, and compares lower-cased candidate values in test vs training folds.
- Guard test: the audit's `sample2_*` items and audit-time Standard findings (scratchpad), run through `data.guarded()`, `nameguard.nameish()` and `verifier.make_droppable("lowrisk")`.
- Python deps installed in the container for this: scipy 1.18.1, scikit-learn 1.10.0, lightgbm 4.7.0.
