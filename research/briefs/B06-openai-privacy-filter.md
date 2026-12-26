# B06 · OpenAI Privacy Filter (OPF) as a recall-first second detector / distillation teacher

New since the plan was written. Bears on H1, H2, H7 and the distilled model. Scout, 2026-12-18.

## What it is
[openai/privacy-filter](https://huggingface.co/openai/privacy-filter), released Apr 2026, **Apache-2.0** (card and
[repo](https://github.com/openai/privacy-filter)). A gpt-oss-style model converted into a *bidirectional* token
classifier: 8 layers, d_model 640, MoE with 128 experts (top-4), **1.4 B parameters, ~50 M active per token**, banded
attention (257-token window), 128k context. 8 labels (account_number, private_address/email/person/phone/url/date,
secret), BIOES + **constrained Viterbi** decoding whose six transition biases are exposed as runtime
precision/recall "operating points". Ships a CLI with `opf eval` and `opf train`; runs on CPU (`--device cpu`) and in
the browser via transformers.js (q4, WebGPU).

## Evidence
From the [model card PDF](https://cdn.openai.com/pdf/c66281ed-b638-456a-8ce1-97e9f5264a90/OpenAI-Privacy-Filter-Model-Card.pdf):
- PII-Masking-300k (remapped): token P 0.940–0.968, **R 0.980–0.981**, span F1 0.926–0.942. Secrets (CredData):
  token R 0.965, span F1 0.62.
- Fine-tuning efficiency on SPY (policy mismatch): F1 0.545 → 0.879 with 1 % of train, 0.962 with 10 %.
- Card's own failure list: uncommon names, initials, honorific-heavy references; over-redaction of public
  entities/orgs; fragmented boundaries in mixed-format text — the same FP classes redactd fights.

Independent results:
- SPY, exact span (in [fastino card](https://huggingface.co/fastino/gliner2-privacy-filter-PII-multi)): OPF
  P 0.24–0.29, R 0.66–0.69 — high recall, low precision zero-shot.
- [2612.17485](https://arxiv.org/abs/2612.17485) on 254 TAB court judgments: **51 % of direct identifiers survive
  zero-shot OPF**; after in-domain fine-tuning only 7 % survive; quasi-identifiers without a label survive 97 %.
- [REDACT benchmark 2606.19881](https://arxiv.org/abs/2606.19881) evaluates OPF among five detectors (stratified by
  sensitivity tier); per-system numbers not extracted from the abstract.

## Fit for redactd
Pros: licence OK; recall-oriented; Viterbi bias = a principled knob for presets/calibration (B03); one long-context
pass avoids chunk-boundary misses; fine-tunes cheaply (the 1 %-of-data result is the best evidence for H2-style
in-domain examples); `OpenMed/privacy-filter-nemotron-v2` shows a 55-label finance-capable fine-tune is feasible
(beware contamination, B05).
Cons: 1.4 B weights (~0.7–1 GB at int4/int8) — large for the browser engine; 8 coarse labels (no IBAN/SWIFT/tax-ID
split — rules cover those anyway); zero-shot precision is poor; MoE ONNX/int8 path untested here. CPU speed is
**not verified** — I found no published CPU latency.

## How it plugs in
1. As an extra detector in `redactd/models.py` (server "Thorough" mode only), its spans merged in `post.py` like
   GLiNER's, with its own per-type thresholds.
2. As a **teacher** for the distilled model (`bench/make_distill.py`): its labels on synthetic/unlabelled text, union
   with current teachers.
3. Its span probabilities as a feature for the H1 verifier.

## Cheapest experiment
`opf eval` / transformers pipeline on the three finance dev sets, CPU, default operating point and the most
recall-leaning one. Measure: direct/indirect recall alone and **unioned with the current pipeline**, FP/1k, and
ms per 1k chars on this container. Keep if union adds ≥ 0.3 pt direct recall on dev at ≤ 1.5× FP and ≤ 2× latency.
