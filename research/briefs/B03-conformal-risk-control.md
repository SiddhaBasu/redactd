# B03 · Conformal risk control for a stated recall floor

**Supports H6**, and is the natural way to set the H1 verifier's threshold. Scout, 2026-12-18.

## What it is
Pick per-type thresholds on a calibration set so that the *miss rate* on new documents is bounded with a stated
confidence, without assumptions about the model. Two flavours:
- **Conformal Risk Control (CRC)**: bounds the *expected* loss, E[miss rate] ≤ α, for any loss that is monotone in
  the threshold. Tight to O(1/n).
- **Learn-then-Test (LTT)**: bounds the loss with high probability, P(miss rate ≤ α) ≥ 1−δ, by multiple testing over
  a grid of thresholds. This is the form that matches "a recall floor we can state with confidence".

## Evidence (all pages opened)
| Source | Result |
|---|---|
| [Conformal Risk Control, Angelopoulos et al. (arXiv 2208.02814, ICLR 2024)](https://arxiv.org/abs/2208.02814) | Controls expected value of any monotone loss; worked examples include bounding **false negative rate** and token-level F1 in NLP. Extensions for distribution shift and multiple risks. |
| [Learn then Test (arXiv 2110.01052)](https://arxiv.org/abs/2110.01052) | Recasts risk control as multiple hypothesis testing; finite-sample high-probability guarantees; controls several risks at once (e.g. FNR and FDR). |
| [Conformal NER (arXiv 2601.16999)](https://arxiv.org/abs/2601.16999) | Prediction sets over full-sentence labelings with unconditional and **class-conditional** coverage; accounts for length, language, entity type, number of entities. Shows conformal methods are workable for NER; prediction sets are not directly a redaction decision. |

No paper found that applies CRC/LTT to PII redaction thresholds specifically (searched; not proof of absence).

## Design notes for redactd (the part that matters)
1. **Unit of exchangeability = document**, not entity: entities in one document are correlated. Use per-document
   loss L_d(λ) = (direct entities in d missed at threshold λ) / (direct entities in d). It is monotone in λ, so
   CRC/LTT apply. Entity-level calibration would overstate confidence.
2. **Recall floor applies only to what the model controls.** Rule/checksum findings are threshold-free; calibrate
   only the model-dependent part, or include rules as fixed in the pipeline when computing L_d.
3. **Mondrian (per-type / per-pack) calibration** needs ~hundreds of documents per stratum: with n calibration docs,
   CRC's slack is ≈ B/(n+1) (B = max loss = 1), so α = 0.5 % needs n ≳ 200 docs per stratum before the bound is
   even attainable. This decides how big the work-pack dev set must be (H9).
4. The guarantee holds only for documents exchangeable with the calibration set. A shift (new document type) voids
   it; say so in the product text, and report per-pack.
5. Presets (H8) are just different loss definitions (which types count), so each preset gets its own calibrated λ.

## Licences
Method only; reference code from the authors exists (not checked). Implementation is ~50 lines of numpy.

## How it plugs into redactd
`bench/calibrate.py` already exists: add a `--crc alpha` / `--ltt alpha delta` mode producing
`lexicon.THRESHOLDS`-shaped output; `bench/score.py` gains a doc-level miss-rate per type.

## Cheapest experiment
Exactly LEDGER H6: on pooled dev docs, 20 random 50/50 calibration/test splits; LTT with α = 1 % direct miss rate,
δ = 0.1; count splits where test miss rate ≤ α (expect ≥ 18/20) and record precision cost. CPU, < 1 hour with cached
findings.
