# B02 · Hard-negative mining and adversarial data generation

**Supports H2** (adversarial loop), and partly H3/H9 (in-domain negatives). Scout, 2026-12-18.

## What it is
Mine the detector's (or verifier's) errors, write look-alike examples that flip the label (a value that looks like a
name/ID but is not personal; a personal value in an unusual surface form), add them to training, repeat. A second
loop uses an "attacker" that tries to recover masked values or re-identify the person, to find what still leaks.

## Evidence (all pages opened)
| Source | Result |
|---|---|
| [Expert-guided adversarial augmentation for NER (arXiv 2203.10693)](https://arxiv.org/abs/2203.10693) | BERT on CoNLL: F1 on an adversarial challenge set **71.8 → 88.8** with 10 % augmentation + mixup, in-domain F1 unchanged (90.8 → 90.8), 5-shot OOD 58.7 → 67.5 (Table 2). Naive adversarial training without mixup helps less on OOD. Code: GitHub GT-SALT (licence not checked). |
| [OpenAI Privacy Filter model card (PDF)](https://cdn.openai.com/pdf/c66281ed-b638-456a-8ce1-97e9f5264a90/OpenAI-Privacy-Filter-Model-Card.pdf), §7.4.2 | Policy mismatch (SPY labels only the author, not other people) gives precision 0.41 zero-shot; fine-tuning on **1 %** of SPY train lifts precision to 0.89 and F1 0.55 → 0.88; 10 % → F1 0.96. Small in-domain negatives fix *policy* FPs fast. |
| [FactMix (arXiv 2208.11464)](https://arxiv.org/abs/2208.11464) / [Counterfactual Generator, EMNLP 2020](https://aclanthology.org/2020.emnlp-main.590) | Swap entities / swap non-entity context to break spurious context–label links; gains on cross-domain NER (abstract-level only, numbers not checked). |
| [Mind the Gap (arXiv 2609.03464)](https://arxiv.org/abs/2609.03464) | Stress test with 7 natural shifts: spaCy, Presidio and an LLM all degrade, with *complementary* failure modes (encoders: unseen surface forms and boundaries; rules: non-standard formats). Benchmark released (licence not checked). |
| Attackers: [infilling re-id (arXiv 2505.12859)](https://arxiv.org/abs/2505.12859), [reasoning + aggregation (2510.09184)](https://arxiv.org/abs/2510.09184) | Up to **80 %** of masked spans recovered with background knowledge; ordering/aggregation makes attacks stronger. |
| Caution: [2603.08207](https://arxiv.org/abs/2603.08207) | Reported re-identification successes are likely inflated by data leakage/contamination; attack numbers on public data are not trustworthy evidence. |

## Licences
Methods only. Generated data is ours if produced by our own templates or a local Apache/MIT model; **no hosted LLM
may see dev documents** (hard rule), so look-alikes must come from templates (`bench/make_adversarial.py` style) or a
local model.

## How it plugs into redactd
- Mining: `bench/devtools.py cache` → list of dev FPs/FNs by shape and type (numbers only in reports).
- Generation: extend `bench/make_adversarial.py` with *negative* templates (product codes, ticker-like tokens,
  public bodies, role titles, "Q3"-style dates, colleague first names in sign-offs that ARE personal) keyed to the
  mined error shapes; disjoint value pools, as now.
- Retrain: the distilled model (`bench/train_deberta.py`) and/or the H1 verifier.
- Attacker loop: a local infill model over redacted dev output counting recovered direct values — a regression
  metric, not a training signal (see B04).

## Cheapest experiment
One round, verifier only (cheaper than retraining the distilled model): mine top-5 FP shapes on dev, generate
500 template negatives + 500 template positives in the same shapes, retrain the B01 logistic/cross-encoder, measure
FP removal and recall on dev with a **fresh** dev split not used for mining. Keep bar as in LEDGER H2.
