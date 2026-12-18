# B01 · Detect-then-verify (cascade / reranker) for de-identification

**Supports H1** (second-stage verifier). Scout, 2026-12-18.

## What it is
A high-recall first stage proposes spans; a cheaper-to-be-wrong second stage looks at each proposal (span + local
context + first-stage scores) and keeps or drops it. Recall is protected because stage 2 may only *remove* proposals,
and rule/checksum-backed findings bypass it. The idea is old in de-identification: Philter is an ordered pipeline of
patterns, statistical models, blacklists and whitelists in which only tokens positively marked safe are kept, and the
i2b2 2014 winners combined CRFs with rules.

## Evidence (all pages opened)
| Source | Setting | Result |
|---|---|---|
| [Noise reduction in BERT NER models (arXiv 2603.00022)](https://arxiv.org/abs/2603.00022) | Clinical NER, MIMIC-III. A supervised "Noise Removal" classifier over the token-probability sequence of each finding (not a plain threshold). | FP spans cut **47–87 %** per entity type, but with **TP drop up to 6 %** (Table 2, hyper-parameters chosen to cap TP loss at 5–6 %). Authors note softmax confidence alone is unreliable for this. |
| [Philter, npj Digit. Med. 2020 (PMC7156708)](https://pmc.ncbi.nlm.nih.gov/articles/PMC7156708/) | Patterns + models + black/whitelists; keep only tokens marked safe | i2b2 2014 test: recall **99.92 %**, precision 78.6 %, F2 94.8 %; UCSF: recall 99.46 %. Shows the cascade shape keeps recall at ~99.5 %+ but leaves precision ~78 %. |
| [i2b2/UTHealth 2014 overview (PMC4989908)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4989908/) | Shared task, 10 teams | "The most successful systems combined conditional random fields and hand-written rules"; 3 of 10 systems had F1 > 0.90. |
| [GPT-NER (arXiv 2304.10428)](https://arxiv.org/abs/2304.10428) | LLM NER | A *self-verification* pass ("is this extracted span really a X?") is used specifically to suppress over-confident false positives. Hosted LLM: method only, not usable with user data. |
| [VerifiNER (arXiv 2402.18374)](https://arxiv.org/abs/2402.18374) | Biomedical NER | Model-agnostic post-hoc verification that revises errors of existing NER systems. Abstract gives no headline number I could verify. |

**Strongest objection.** The only quantified encoder-verifier result (2603.00022) buys its FP reduction with
1–6 % TP loss, i.e. 10–60× the H1 keep bar of ≤0.1 pt direct recall. A verifier only helps us if it is restricted to
*indirect / low-risk* types or if it is calibrated with a recall guarantee (see B03). It also needs examples of our
own FPs; with dev FPs only, overfitting to dev is the same trap as the withdrawn DEMOGRAPHIC filter.

## Licences
Method only. Code for 2603.00022 not found (not verified). Philter: BSD-3-Clause
([LICENSE](https://raw.githubusercontent.com/BCHSI/philter-ucsf/master/LICENSE)), not needed.

## How it plugs into redactd
- Verifier runs inside `redactd/post.py` `finalize()` after merge and before propagate, only on spans whose
  `source` is a model and whose `why` has no rule/checksum id. Output: drop / keep. It must also be portable to
  `apps/web/lib/redact.ts` (so: a tiny ONNX classifier or a logistic model over features, not an LLM).
- Features that are cheap and parity-safe: first-stage score, agreement count across `sources`, span length, shape
  class, coarse type, ±64-char context embedding from the distilled model's last layer (already computed).
- Train on `bench/devtools.py cache` outputs: label = span overlaps gold or not.

## Cheapest experiment
On cached dev findings, fit a logistic regression (no new model) on the features above, per coarse type, with
5-fold doc-level CV. Report FP spans removed vs direct/indirect recall lost at the operating point picked by B03's
calibration. If logistic already reaches ≥20 % FP removal at ≤0.1 pt direct loss, then try a small cross-encoder.
Half a day, CPU only.
