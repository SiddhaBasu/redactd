# B04 · Evaluation practice: TAB, i2b2/n2c2, re-identification risk

Recommends changes to `bench/score.py`. Scout, 2026-12-18.

## What the field uses
**Text Anonymization Benchmark (TAB)** — [paper, arXiv 2202.00443](https://arxiv.org/abs/2202.00443); data
[ildpil/text-anonymization-benchmark](https://huggingface.co/datasets/ildpil/text-anonymization-benchmark) (HF tag:
**MIT**); [GitHub](https://github.com/NorskRegnesentral/text-anonymization-benchmark). 1,268 ECHR court cases with
masking decisions, direct vs quasi identifier, confidential attributes and **co-reference**. Metrics (§6):
- **ER_di / ER_qi — entity-level recall**: an entity counts as protected only if **all** of its mentions are masked
  (mentions grouped by exact string + annotated co-reference). Micro-averaged over annotators.
- **WP_di+qi — weighted precision**: each needlessly masked token weighted by its information content
  IC = −log P(token) from a masked LM, so masking rare informative words costs more than masking "the".
- Recall is primary; F2 rather than F1 is cited as the field's convention.
- Why it matters (Table 7): Presidio's mention-level recall ≈ 0.70 hid an **ER_di of 0.46** (it missed every case
  number). Mention-level recall hides document-breaking misses.

**i2b2/UTHealth 2014** — [overview (PMC4989908)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4989908/): micro-averaged
P/R/F1 at **entity (exact offsets)** and **token** level, on two category sets (HIPAA-PHI and the stricter i2b2-PHI),
plus a **binary PHI-vs-not** evaluation; primary metric micro-F1; scripts at
[kotfic/i2b2_evaluation_scripts v1.2.1](https://github.com/kotfic/i2b2_evaluation_scripts/tree/v1.2.1). Data needs a
DUA (n2c2): not usable by us, and clinical anyway.

**Philter** ([PMC7156708](https://pmc.ncbi.nlm.nih.gov/articles/PMC7156708/)) reports recall as primary and F2 as
secondary, precision for reference — same priority order as redactd.

**Re-identification risk.** Attack-based measures exist ([infill re-id, 2505.12859](https://arxiv.org/abs/2505.12859);
[2510.09184](https://arxiv.org/abs/2510.09184); TAB-era [privacy risk indicators, 2310.14312](https://arxiv.org/abs/2310.14312)),
and [OPF-leaves-behind (2612.17485)](https://arxiv.org/abs/2612.17485) shows a fixed taxonomy can remove direct IDs yet
let an attacker pick the right person out of 100,000 in 27 % of synthetic profiles. But
[2603.08207](https://arxiv.org/abs/2603.08207) argues attack numbers on public data are inflated by leakage. Treat
re-id as a diagnostic, not a headline.

## What redactd already has vs gaps (`bench/score.py`)
Has: entity recall @50/@90 by tier (≈ mention-level, per gold span), char P/R/F1/**F2**, span precision, FP/1k chars,
doc-level clean rate, type accuracy. Gaps:
1. **No entity-level (all-mentions) recall.** A name masked 3 of 4 times counts as 75 % recall today; TAB counts it
   as a miss. Our gold has no co-reference, but **exact-string grouping** within a document is a sound lower bound and
   free. Directly measures what `propagate` in `post.py` is for.
2. **No leak metric in score.py** — the report's "gold direct values still in output" string search is the closest
   thing to "no direct identifier left"; promote it to a scored metric per tier.
3. Precision is uniform per char. IC-weighting (WP) needs a masked LM pass; optional, low priority.

## Recommendation (adopt in this order)
1. `ER_direct` / `ER_indirect`: entity = (doc, normalised gold string, tier); protected iff every occurrence has
   ≥50 % (and ≥90 %) chars covered. Report next to current recall. **Make ER_direct@50 the headline recall.**
2. `leak_direct`: count of gold direct strings found verbatim in rendered output, per 100 docs (already computed in
   `bench/leak_diag.py`/report; move into score so every experiment gets it).
3. Keep char F2 as the single trade-off number (matches TAB/Philter convention).
4. Report **doc-level miss rate** per type — it is the loss B03 calibrates.
5. Later: TAB itself as an external DEV sanity set for the work pack's quasi-identifiers (MIT; court text, not
   finance), never for tuning thresholds of finance types.

## Cheapest experiment
Implement (1) and (2) in score.py (~40 lines), re-score cached dev runs with `bench/compare.py --rescore`, and check
how far ER_direct sits below current direct_recall50. If the gap is > 0.3 pt, propagation misses are a real target.
