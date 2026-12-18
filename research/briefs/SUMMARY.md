# Scout summary · 2026-12-18

Nine briefs, one page each. Every cited page was opened (arXiv abstracts/PDFs, HF cards/API, PMC full text,
licence pages); claims I could not verify are marked as such in the briefs.

| Brief | Topic | LEDGER |
|---|---|---|
| [B01](B01-detect-then-verify.md) | Detect-then-verify / cascades | H1 |
| [B02](B02-hard-negatives-adversarial.md) | Hard negatives, adversarial generation, attackers | H2 |
| [B03](B03-conformal-risk-control.md) | Conformal risk control / Learn-then-Test | H6 (and H1 threshold, H8) |
| [B04](B04-evaluation-metrics.md) | TAB, i2b2, re-id risk → bench/score.py | all |
| [B05](B05-open-pii-detectors.md) | Open PII detectors and licences | detector choice |
| [B06](B06-openai-privacy-filter.md) | OpenAI Privacy Filter (Apache-2.0) | new H10 |
| [B07](B07-work-finance-datasets.md) | Finance/work dev datasets | H9, H5 |
| [B08](B08-structured-column-types.md) | Field-name typing in structured data | H4 |
| [B09](B09-small-local-llm-verifier.md) | Small Apache/MIT LLMs on CPU | H7 |

## Top 5, ranked
1. **Adopt TAB-style entity-level recall and a leak count in `bench/score.py` (B04).** An entity is protected only
   if *all* its mentions are masked; TAB showed mention-level recall hid a direct-identifier recall of 0.46 for
   Presidio. Exact-string grouping gives it free on our gold. Cheapest item, and every other experiment needs the
   right yardstick first.
2. **Learn-then-Test / conformal risk control at the *document* level (B03, H6).** It is the only published route
   to "a recall floor we can state with confidence", it sets the H1 verifier's threshold and per-preset thresholds
   (H8) with the same code, and needs no new model. Key design point: documents, not entities, are the exchangeable
   unit; with doc-level loss, α = 0.5 % needs ≳ 200 calibration docs per stratum.
3. **OpenAI Privacy Filter as an extra recall-first detector and distillation teacher (B06).** Apache-2.0,
   1.4 B params but ~50 M active, token recall ~0.98 on PII-Masking-300k, tunable Viterbi operating points, cheap
   fine-tuning (F1 0.55 → 0.88 with 1 % of in-domain data). Weak zero-shot precision and unknown CPU speed, so test
   it as a *union* member and as a teacher, server-side only.
4. **Verifier (H1), but restricted and calibrated (B01).** The only quantified encoder-verifier result cut FPs
   47–87 % at a 1–6 % TP cost — far outside H1's 0.1 pt bar. Restrict it to model-only, non-checksum, lower-risk
   spans and set its threshold with #2; start with logistic regression on cached features before any new model.
5. **Build the work dev set now from Nemotron-PII test (non-finance) + PII-TRACE chat subset, and test H4's upper
   bound before building parsers (B07, B08).** Over 1,000 work-type documents match in the Nemotron test split alone
   (keyword matches on `document_type`: email 622, performance 716, employee 1,158, offer 172, payroll 68; overlapping); PII-TRACE (MIT) covers chat with recurring mentions and PII-free
   conversations for FPs. Salary tables, signatures and quoted replies must be synthesised by us.

Not recommended now: runtime small LLM per finding (H7, B09) — evidence favours distilling LLM judgements into the
encoder (SHIELD) and multi-stage LLM setups did not beat one calibrated pass (2608.17051). Keep H7 as an offline
teacher idea. Real Enron data: owner's decision (real people), and annotation licences are unclear.

## Proposed LEDGER additions (supervisor decides)
| ID | Hypothesis | Keep if (dev) | Kill if |
|---|---|---|---|
| H10 | Adding `openai/privacy-filter` (server-only) as a detector, unioned with current findings, raises direct recall | ≥ +0.3 pt direct recall (ER_direct@50) on pooled finance dev at ≤ 1.5× FP/1k and ≤ 2× server latency | < +0.1 pt, or > 3× latency |
| H11 | All-mentions (entity-level) recall is measurably below per-span recall, and better propagation closes it | ER_direct@50 gap to direct_recall50 ≥ 0.3 pt on dev, and a propagation change closes ≥ half of it at ≤ +5 % FP/1k | gap < 0.1 pt (metric adopted anyway, no work item) |
| H12 | An offline teacher (OPF and/or a local Apache LLM) labelling synthetic work-pack text improves the distilled model on work dev | ≥ +1 pt indirect recall and ≥ 10 % fewer FPs on work dev, direct recall not lower | no gain after one round |

Also proposed for DECISIONS: **do not use NVIDIA gliner-PII or OpenMed privacy-filter-nemotron scores on
`eval_nemotron_fin_structured` / `eval_gretel_en`** — those models trained on Nemotron-PII (NVIDIA: all ~100k records,
test split included) and gretel-pii-masking-en-v1 (OpenMed: splits not stated), so their held-out scores are
contaminated. NVIDIA gliner-PII is also excluded from shipping: NVIDIA Open Model License, not Apache/MIT.

## Critiques of existing LEDGER entries
- H1: keep bar (≥ 40 % FP removed at ≤ 0.1 pt direct loss) is far above anything published for encoder verifiers;
  expect to need restriction to non-direct spans. Fine as a bar, but plan for the kill.
- H6: state α, δ and the stratum (pack × preset) in the bar; "coverage holds in ≥ 19/20 splits" fits LTT with δ = 0.05.
- H4: run B08's upper-bound count first; it may park H4 in an hour.
