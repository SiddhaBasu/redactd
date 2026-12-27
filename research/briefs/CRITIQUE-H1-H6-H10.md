# Critique · H1, H6, H10 (protocol step 2)

Scout, 2026-12-18. Strongest objection and a cheaper test for each hypothesis. Dev data only: the H10 measurements
used 20 documents from `eval_gretel_fin` and `eval_nemotron_fin` (10 each, seeded shuffle). No held-out set was opened.
Recall headroom figures come from `bench/out/report.json` (13 Nov 2026 run, Thorough mode, raw labels). They may have
moved since, so re-check them against a current cache.

## H1 · Second-stage verifier

**Strongest objection: on Gretel, the "false positives" it learns from are partly real PII.** The report says
Gretel leaves real PII unlabelled, and its dev char precision is only 29.9 %, against 66.9 % on Nemotron. A verifier
trained to remove spans that don't overlap gold will learn to un-redact *unlabelled true PII*. That is a leak the
recall metric cannot see, because the leaked value was never in gold. The published evidence (B01) already shows a
1–6 % true-positive cost for encoder verifiers before any label noise is added. Second: the dev sets were tuned on,
so the verifier would learn the residue of hand rules. That is the DEMOGRAPHIC trap again.

**Cheaper test (before training anything):**
1. *Label audit:* hand-check 100 sampled dev "FP" spans, stratified Gretel / Nemotron. Dev text is synthetic and may
   be read. Count the share that are really PII. If it is above 10 % on Gretel, train and score H1 on Nemotron dev
   only, or fix gold first via `bench/gold_policy.py`.
2. *Ceiling:* on cached dev findings, count the FP spans that are model-only, have no rule or checksum in `why`, and
   are not of a direct type. That count is the most H1 can ever remove. If it is under 40 % of all FPs, H1's keep bar
   is unreachable by construction: lower the bar or drop the idea.
3. *Two-feature baseline:* logistic regression on (max score, number of agreeing sources) only. If that already
   removes ≥ 20 % of FPs at the recall bar, the verifier's value is mostly a better threshold, and that belongs to H6.

## H6 · Conformal calibration with the document as the unit

**Strongest objection: the calibration data has been tuned on, so the bound will be optimistic.** Conformal
guarantees need calibration documents that are exchangeable with future ones *and untouched by fitting*. Rules,
word lists and thresholds were written against these dev sets. That is exactly why the shape filters looked free on
dev and cost 2 pt on held-out. A bound computed on dev inherits that bias. Second: "coverage holds in ≥ 19/20 random
dev splits" is a weak test. The splits overlap, so they are not independent. Conformal risk control promises the
miss rate in *expectation*, not in 95 % of splits. And with only a handful of miss events the check is nearly
uninformative (see the H10 headroom below: 4 direct misses in 3,195). Third: most direct identifiers are found by
rules or checksums, which have no threshold, so the direct miss rate may barely move with the model threshold.

**Cheaper test:**
1. *Is there a knob?* From cached dev findings, plot document-level direct and indirect miss rate against the model
   threshold for each type. Where the curve is flat (rule-dominated), conformal adds nothing; apply H6 to indirect
   types and to model-only direct types.
2. *Shift test, which is what users experience:* calibrate on Gretel dev, test on Nemotron dev, then the reverse.
   If the target α fails across sources, the stated floor should be per-source or carry a shift caveat. A random
   split cannot show this.
3. Ask the data engineer for a **fresh calibration split** that no rule has been tuned on: unused Gretel or
   Nemotron *test* documents, disjoint from every held-out set. Use it only for calibration.
4. Rewrite the bar as Learn-then-Test with explicit α, δ and stratum. Example: direct miss rate ≤ 1 % with
   probability ≥ 0.9 per pack. Check it on the fresh split, not on overlapping dev splits.

## H10 · openai/privacy-filter as a union detector

### Measurements (CPU, this container: 4 vCPU, 15 GB RAM; 20 dev docs, 954 chars and 223 tokens on average)
| Runtime | Threads | Peak RSS | p50 ms/doc | p95 ms/doc | ms / 1k chars |
|---|---:|---:|---:|---:|---:|
| OPF ONNX int8 (`onnx/model_quantized`, 1.6 GB on disk) | 4 | 2.1 GB | 281 | 420 | 299 |
| OPF ONNX int8 | 1 | 2.1 GB | 884 | 1,260 | 965 |
| OPF PyTorch bf16 (2.8 GB on disk) | 4 | 3.3 GB | 460 | 619 | 484 |
| OPF PyTorch fp32 | 4 | 8.7 GB | 392 | 607 | 438 |
| Reference: shipped GLiNER-PII base quint8 (`redactd.models.GlinerOnnx`), same docs | 1 | 1.2 GB | 385 | 1,868 | 727 |
| Reference: same GLiNER | 4 | 1.1 GB | 151 | 623 | 260 |

ONNX session load took about 0.1 s and PyTorch about 1–4 s. Peak RSS includes the tokenizer and Python. Latency
per document is one forward pass over the whole document (no chunking) and excludes Viterbi decoding. Sanity check
with argmax decoding, OPF alone: direct recall@50 = 0.80 on the 70 gold direct spans in these 20 docs. Its 8 labels
do not cover several finance direct types, so this is only a check that the model runs correctly. It is not an
accuracy result.

**Latency against the H10 bar (≤ 2× server latency).** GLiNER takes about 88 % of pipeline time (report stage
shares), so the pipeline is about 1.14 × GLiNER. Adding OPF in series gives about 2.2× at 1 thread
((727/0.88 + 965) / (727/0.88)) and about 2.0× at 4 threads. **H10 sits at or just over its latency bar.** It would
need to run in parallel with GLiNER, or only on parts of a document. Memory per server worker roughly triples
(about +2.1 GB for each worker). Browser use is not realistic: the smallest variant, q4, is 0.9 GB.

### Strongest objection: the direct-recall keep bar cannot be reached on finance dev
In the latest report, the pooled finance dev sets have **4 direct misses in 3,195 direct gold spans**
(`eval_gretel_fin` 3/690, `eval_nemotron_fin` 1/1,412, `dev_nemotron_fin_structured` 0/1,093). Even if OPF caught
every one, the gain would be **+0.13 pt**, below the +0.3 pt keep bar and barely above the +0.1 pt kill bar. A union
can only add false positives. OPF is recall-tuned with poor zero-shot precision (SPY P 0.24–0.29, B06), and its
`private_date` label fires on dates that redactd deliberately keeps. The finance dev sets are saturated for direct
recall, so they cannot show H10's value either way.

### Cheaper test and suggested re-specification
1. *Miss-only probe (minutes):* run OPF only on the dev documents that have a direct or indirect miss in the cache.
   Count the misses it covers, and the new FP spans it adds in those documents. This is the full upside, almost for
   free.
2. Re-state the keep bar where there is headroom:
   - **indirect** recall on finance dev: about 61 misses in 1,628 indirect spans (Gretel 97.3 %, Nemotron 97.7 %,
     structured 94.0 %);
   - **direct@90** recall, which measures boundary completeness;
   - or the **work and chat dev sets** (B07, PII-TRACE), where the current pipeline is untested.
   Suggested: keep if ≥ +1 pt indirect recall (or ≥ +0.5 pt direct@90) on pooled dev at ≤ 1.3× FP/1k with OPF
   restricted to the labels redactd keeps (no `private_date` unless the preset wants dates); kill if < +0.3 pt.
3. Run OPF with its recall-leaning Viterbi operating point and with the default one. Report both, so the result is
   not an artefact of argmax decoding.

Scripts used (scratchpad, not committed): one timing script for OPF (ONNX and PyTorch) and one for GLiNER, both
printing only the numbers above.
