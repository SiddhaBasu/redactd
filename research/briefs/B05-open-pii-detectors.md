# B05 · Open PII detectors and their licences (Dec 2026)

Scout, 2026-12-18. Licences read from each Hugging Face model card / API (`cardData.license`) on 2026-12-18.
"Ship?" = allowed by the hard rule (Apache-2.0 or MIT only).

| Model | Params | Licence | Ship? | Published evidence (from its card unless noted) |
|---|---|---|---|---|
| [openai/privacy-filter](https://huggingface.co/openai/privacy-filter) (Apr 2026) | 1.4 B total, ~50 M active (MoE), 128k ctx | Apache-2.0 | **yes** | PII-Masking-300k span F1 0.926–0.942; token recall 0.98. 8 labels only. See **B06**. |
| [OpenMed/privacy-filter-nemotron-v2](https://huggingface.co/OpenMed/privacy-filter-nemotron-v2) | 1.4 B (OPF fine-tune) | Apache-2.0 | yes, but see contamination | 55 Nemotron labels; trained on Nemotron-PII + gretel-pii-masking-en-v1 + ai4privacy openpii (splits not stated). No eval table on card. |
| [fastino/gliner2-privacy-filter-PII-multi](https://huggingface.co/fastino/gliner2-privacy-filter-PII-multi) | 307 M (GLiNER2 base 205 M) | Apache-2.0 | yes | SPY (exact span): avg F1 **0.477** vs nvidia/gliner-PII 0.400, urchade 0.398, OPF 0.380; precision only 0.35–0.37. |
| [knowledgator/gliner-pii-base-v1.0](https://huggingface.co/knowledgator/gliner-pii-base-v1.0) (redactd ships a Knowledgator GLiNER-PII today) | base | Apache-2.0 | yes | On Knowledgator's own synthetic-multi-pii-ner-v1: F1 edge 75.5, small 76.8, base 81.0, **large 83.3** (P 87.4 / R 79.4). |
| [urchade/gliner_multi_pii-v1](https://huggingface.co/urchade/gliner_multi_pii-v1) | — | Apache-2.0 | yes | 76.9 F1 on the same Knowledgator table. |
| [gretelai/gretel-gliner-bi-large-v1.0](https://huggingface.co/gretelai/gretel-gliner-bi-large-v1.0) | — | Apache-2.0 | yes | Bi-encoder; card numbers not re-checked. |
| [E3-JSI/gliner-multi-pii-domains-v1](https://huggingface.co/E3-JSI/gliner-multi-pii-domains-v1) | 289 M | Apache-2.0 | yes | 76.4 F1 on the Knowledgator table. |
| [hivetrace/gliner-guard-uniencoder](https://huggingface.co/hivetrace/gliner-guard-uniencoder) ([paper 2605.05277](https://arxiv.org/abs/2605.05277)) | 147 M (mmBERT-small) | Apache-2.0 | yes | Safety + PII in one pass; ships [PII-Bench](https://huggingface.co/datasets/hivetrace/pii-bench) (Apache-2.0, **Russian** support/HR chat). |
| [OpenMed/OpenMed-PII-SuperClinical-Small-44M-v1](https://huggingface.co/OpenMed/OpenMed-PII-SuperClinical-Small-44M-v1) (redactd's current token classifier) / Large-434M | 44 M / 434 M | Apache-2.0 | yes | Clinical-leaning. |
| [perplexity-ai/PII-Tracer](https://huggingface.co/perplexity-ai/PII-Tracer-GGUF) ([paper 2609.22200](https://arxiv.org/abs/2609.22200)) | ~600 M bidirectional Qwen3 | MIT | yes | Built for **multi-turn chat**, covers every mention of a recurring identifier; "highest entity-level coverage" on PII-TRACE (paper abstract). Relevant to work pack chat. |
| [gravitee-io/bert-small-pii-detection](https://huggingface.co/gravitee-io/bert-small-pii-detection) | 29 M | Apache-2.0 | yes | Gravitee's GLiNER variant: P 81.3 / R 56.8 on the Knowledgator table — too low recall. |
| [nvidia/gliner-PII](https://huggingface.co/nvidia/gliner-PII) | — | **NVIDIA Open Model License** | **no** | Strict F1 0.70 Argilla, 0.64 AI4Privacy, 0.87 Nemotron-PII. The [licence](https://www.nvidia.com/en-us/agreements/enterprise-software/nvidia-open-model-license/) is commercially usable but is *not* Apache/MIT: revocable on guardrail circumvention, NVIDIA may update terms, NOTICE requirement. Fails the hard rule. |
| [iiiorg/piiranha-v1](https://huggingface.co/iiiorg/piiranha-v1-detect-personal-information) | 278 M | CC-BY-NC-ND-4.0 | **never** | Banned by owner. |
| Qwen2.5-3B (any PII fine-tune) | 3 B | Qwen research licence | **no** | Excluded by owner. |

**Rule/toolkits:** [Presidio](https://github.com/microsoft/presidio) MIT (analyzer 2.2.366 on PyPI; TAB measured
ER_di 0.46 for default Presidio, B04). Philter BSD-3-Clause (code, clinical, not needed). spaCy `en_core_web_trf/lg`
MIT. `gliner` 0.2.30 and `gliner2` 2.2.0 libraries Apache-2.0 (PyPI).

## Contamination warning (important for bench/compare.py)
Our held-out sets `eval_nemotron_fin_structured` and `eval_gretel_en` come from the **test** splits of Nemotron-PII and
gretel-pii-masking-en-v1. NVIDIA's card lists "~100k records" of Nemotron-PII for training — the whole dataset,
test split included. OpenMed's privacy-filter-nemotron(-v2) trained on both datasets without stating splits.
**Their scores on those held-out sets are not comparable to ours** and must not be used to pick a detector.

## How it plugs in
Candidates go through `bench/compare.py` on dev sets only. Swapping/adding a detector is a `redactd/models.py`
change plus ONNX export (`bench/export_onnx.py`).

## Cheapest experiment
Add `openai/privacy-filter` and `fastino/gliner2-privacy-filter-PII-multi` as compare.py detectors on the three
finance dev sets; report direct/indirect recall and FP/1k. Union-with-current is the interesting number (B06).
