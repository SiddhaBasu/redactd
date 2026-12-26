# B09 · Small local Apache/MIT LLMs as a CPU verifier

**Bears on H7** (LLM resolves the hardest ambiguous findings). Scout, 2026-12-18.

## Candidates (licence from HF `cardData.license`, params from safetensors metadata, 2026-12-18)
| Model | Params | Licence | Note |
|---|---|---|---|
| [Qwen/Qwen3-0.6B](https://huggingface.co/Qwen/Qwen3-0.6B) | 0.75 B | Apache-2.0 | Text-only, mature llama.cpp/ONNX support. |
| [Qwen/Qwen3-1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) | 2.0 B | Apache-2.0 | Good default for a yes/no verifier. |
| [Qwen/Qwen3-4B](https://huggingface.co/Qwen/Qwen3-4B) | 4.0 B | Apache-2.0 | Upper bound for CPU. |
| [Qwen/Qwen3.5-0.8B](https://huggingface.co/Qwen/Qwen3.5-0.8B) / [2B](https://huggingface.co/Qwen/Qwen3.5-2B) | 0.87 / 2.3 B | Apache-2.0 | Vision-language, hybrid Gated-DeltaNet + MoE (card); CPU runtime support less proven. |
| [google/gemma-4-E2B-it](https://huggingface.co/google/gemma-4-E2B-it) | ~5 B stored (E2B "effective 2B") | **Apache-2.0** (Gemma 4 changed licence; [licence page](https://ai.google.dev/gemma/docs/gemma_4_license) is the Apache text) | Gemma 3 and earlier were under Gemma terms — **only Gemma 4** qualifies. |
| [ibm-granite/granite-4.0-h-1b](https://huggingface.co/ibm-granite/granite-4.0-h-1b) / [granite-4.0-micro](https://huggingface.co/ibm-granite/granite-4.0-micro) / [granite-4.2-3b](https://huggingface.co/ibm-granite/granite-4.2-3b) | 1.5 / 3.4 / 3.7 B | Apache-2.0 | Enterprise-oriented. |
| [HuggingFaceTB/SmolLM3-3B](https://huggingface.co/HuggingFaceTB/SmolLM3-3B) | 3.1 B | Apache-2.0 | Fully open recipe. |
| [microsoft/Phi-4-mini-instruct](https://huggingface.co/microsoft/Phi-4-mini-instruct) | 3.8 B | MIT | |
| [mistralai/Ministral-3-3B-Instruct-2512](https://huggingface.co/mistralai/Ministral-3-3B-Instruct-2512) | 3 B | Apache-2.0 | (older Ministral-8B-2410 is "other": excluded) |
| Excluded | | | Qwen2.5-3B (owner rule; licence "other"), Llama 3.2 (Llama licence), Gemma 3 (Gemma terms), LiquidAI LFM2 ("other"). |

**Speed: not verified.** I found no trustworthy published CPU latency for a "verify this span" prompt; it must be
measured here. Order-of-magnitude reasoning only: a verifier call is prefill-dominated (~150–250 tokens of context,
1–2 output tokens), so cost scales with params × prompt tokens; 1–2 B models are the realistic ceiling for H7's
1 s/doc if only a few findings per doc are sent.

## Evidence that an LLM verifier helps (and where it does not)
- [Institution-specific prompting (2608.17051)](https://arxiv.org/abs/2608.17051): LLMs beat purpose-built de-id
  (F1 0.918 vs TiDE 0.779), and a prompt telling the model *not* to over-redact restored precision — but **no
  multi-agent/ensemble configuration beat a calibrated single pass**. Mostly large models; local-small not isolated.
- [MathEd-PII (2602.16571)](https://arxiv.org/abs/2602.16571): domain-aware prompting cut numeric false positives
  (F1 0.38 Presidio → 0.80–0.82); the numeric-ambiguity FP class is close to our finance FPs.
- [SHIELD (2605.03301)](https://arxiv.org/abs/2605.03301): LLM teacher → distilled DeBERTa reached P 0.89 / R 0.88
  on workstation hardware, trailing the teacher on recall (0.81 vs 0.90 macro). Suggests **distil the LLM's
  judgements into the encoder** rather than run the LLM per finding.
- [Mind the Gap (2609.03464)](https://arxiv.org/abs/2609.03464): a 3 B LLM showed entity-type confusion and generation
  instability out of distribution.

## How it plugs in
Server-only (cannot run in the browser engine at this size), behind the H1 verifier: only findings the verifier
scores in an uncertain band go to the LLM, constrained to a single-token yes/no with logprobs (no free generation);
the logprob is a calibratable score (B03). Never drops rule/checksum findings. Better long-term path: use it
offline as a **teacher** for the H1 verifier / distilled model (H2 data), keeping the product LLM-free.

## Cheapest experiment
Take ~300 dev findings in the verifier's uncertain band (from EXA's H1 run). Score them with Qwen3-1.7B and
Granite-4.0-h-1b via llama.cpp Q4 on this container, yes/no logprob, two prompt variants. Report AUROC vs the H1
verifier on the same findings and ms/finding. Kill H7 early if AUROC gain < 0.03 or > 300 ms/finding.
