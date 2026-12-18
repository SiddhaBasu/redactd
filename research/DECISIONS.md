# Decisions

| Date | Decision | Why |
|---|---|---|
| 2026-12-18 | Program started with the smaller team (supervisor, scout, experimenter A, data engineer) | Owner's choice |
| 2026-12-18 | Work pack added alongside the finance pack | Owner: anything shared between colleagues (emails, messages, meeting notes, employee documents, salaries) |
| 2026-12-18 | First DEMOGRAPHIC cue filter withdrawn | Lost medical and finance recall on held-out sets; model files health data under DEMOGRAPHIC |
| 2026-12-18 | nvidia/gliner-PII cannot ship (licence: other, NVIDIA Open Model License) | Scout B05; verified on Hugging Face |
| 2026-12-18 | NVIDIA gliner-PII and OpenMed held-out scores flagged as possibly contaminated (trained on Nemotron-PII/Gretel data that our held-out sets come from) | Scout B05 |
| 2026-12-18 | Adopt TAB-style entity-level recall and a leak count in bench/score.py (Scout #1) | Cheap, and every experiment needs the right yardstick; assigned to EXA before H1 |
| 2026-12-18 | Work dev data must not reuse Nemotron-PII or Gretel test-split documents | Our held-out sets come from those splits; reuse would leak held-out data into tuning |
| 2026-12-18 | H4 (structure parsing) raised to top priority for the next experimenter | Finance v2 baselines: FP/1k is worst on ISO 20022 XML (50.9), W-2 (42.9), trade confirmations (39.9), MT103 (38.1) |
| 2026-12-18 | H10 keep bar revised to indirect recall (critique: direct-recall ceiling is +0.13 pt) | CRITIQUE-H1-H6-H10.md |
| 2026-12-18 | H1 gated on an FP label audit first: Gretel dev "false positives" may be unlabelled real PII; a verifier trained on them would learn to leak | CRITIQUE-H1-H6-H10.md |
| 2026-12-18 | H6 calibrates on data nobody tuned on (dev_work / dev_finance_v2 or a fresh split), not on the old dev sets | CRITIQUE: bounds on tuned data are optimistic |
| 2026-12-18 | H1 may proceed; scored primarily on the two Nemotron dev sets plus the synthetic dev sets; must carry a never-un-redact guard for the real-PII shapes the audit found | FP-AUDIT.md: ~86% of sampled FPs are true FPs pooled; Gretel real-PII share CI 4.1-12.7% |
| 2026-12-18 | Duplicate document ids in eval_nemotron_fin (2) and dev_nemotron_fin_structured (1) to be fixed on dev sets; held-out sets checked by the data engineer | FP-AUDIT.md hygiene note |
| 2026-12-18 | Hard v2 sets accepted (dev on program branch, held-out on research-heldout); doc_type added to every set, verified text/spans/ids byte-identical | Merge check by supervisor |
| 2026-12-18 | H13 (recall on hard text) opened: doc-level direct recall is 81-87% on the hard sets vs 99% on v1 | Data engineer baselines |
| 2026-12-18 | B10 field dictionary accepted as H4 input; H4 to classify by party-vs-agent role (ISO 20022 ancestor, FIX PartyRole), not by leaf tag | Scout B10: current rules tag bank/agent names and addresses as personal |
| 2026-12-18 | OWNER DECISION PENDING: are institutional identifiers (bank BICs, ABA routing numbers, employer EINs, bank-side accounts in MT 53B/57B) personal? Today they are gold direct types | Specs say not personal; changing it changes gold and the direct denominator |
| 2026-12-18 | All three workers stopped at 08:20-08:47 UTC on the account's monthly spend limit (429 usage_limit_reached); no new commits since. Experimenter A's H1 ELECTRA verifier and H6 harness exist only in its container (never pushed) | Supervisor check-in 12:48 UTC; restart needs the owner's go-ahead on spend |
| 2026-12-18 | Data engineer resumed after the spend stop: held-out ids synced on research-heldout; structured-payments dev pack (200 docs, party/institution roles) merged as the H4 dev set; held-out twin stays on research-heldout | Standard baseline: recall at ceiling (direct 99.6/99.1), precision poor (span P 30.8, FP/1k 32.6, party-only FP/1k 36.2); institution values and never-redact refs are the FP source, i.e. H4's target |
| 2026-12-18 | OWNER DECISION PENDING: shipped "Share with LLM" and "Analytics" presets exclude DATE and so leave dates of birth visible (direct tier); ADDRESS mixes street (direct) with city/country (indirect). B12 proposes splitting DATE into DOB vs other dates and ADDRESS into street vs place; no vendor checked puts DOB under a generic dates toggle | Scout B12, confirmed on one synthetic sentence |
| 2026-12-18 | EXP-001 (H1) critique accepted: leave-one-set-out is the deployment estimate (0.28 pt direct lost; dev_work_hard 0.90 pt), fails the bar; 75% of candidate values appear in training folds. Under the v2 guard the ceiling is 32.3% FP removed, below the 40% KEEP bar; honest result 26.4%. H1 parked pending (a) owner decision on restating KEEP relative to the guard ceiling, (b) out-of-sample FP audit on hard sets, (c) guard gaps (ADDRESS w/o digits, SECRET, DOB under distant header) | CRITIQUE-EXP-001-002.md |
| 2026-12-18 | No H6 verdict: EXP-002 used the v1 lowrisk droppable set (11/21 audited real-PII items droppable); rerun on v2 with the guard and a train/calibrate/test split | CRITIQUE-EXP-001-002.md |
