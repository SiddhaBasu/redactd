# Research ledger

Status: proposed / critiqued / running / kept / killed / parked. Bars are fixed before the experiment runs.
Owner abbreviations: SUP supervisor, SCO scout, EXA experimenter A, DAT data engineer.

| ID | Hypothesis | Owner | Status | Keep if (dev) | Kill if | Latest result |
|---|---|---|---|---|---|---|
| H1 | Second-stage verifier un-redacts low-risk false positives (finding + ±64 chars context); never drops rule/checksum-backed direct identifiers | EXA | proposed | ≥40% FP spans removed at ≤0.1 pt direct and ≤0.3 pt indirect recall lost | <20% removed at that cost | – |
| H2 | Adversarial loop: mine verifier errors, generate look-alikes, retrain; attacker tries re-identification | EXA (after H1) | proposed | ≥10% relative gain in FPs removed, no recall loss | no gain after 2 rounds | – |
| H3 | Retrain Standard model with separate HEALTH label + field-name negatives | SUP (needs GPU OK) | parked | DEMOGRAPHIC FPs −50% at equal recall | < −20% | – |
| H4 | Structure-aware parsing (CSV/JSON/XML/key-value/EDI/FIX/SWIFT) types values by field name | unassigned (top priority for next worker) | proposed | indirect +2 pt and precision +10 pt on structured dev | under half of that | – |
| H5 | Finance document-type router with per-type checks | unassigned | proposed | router acc ≥95% and per-type beats global | acc <90% | – |
| H6 | Conformal calibration of per-type thresholds gives a recall floor with stated confidence | EXA | proposed | coverage holds in ≥19/20 random dev splits | coverage fails or precision collapses | – |
| H7 | Small local Apache/MIT LLM resolves the hardest ambiguous findings | unassigned | proposed | +5 pt F2 on those over H1 within 1 s/doc | >2 s/doc or no gain | – |
| H8 | Redaction presets (Everything / People only / Financial identifiers only / Custom) with per-preset recall | builder (later) | proposed | per-preset recall meets targets | – | – |
| H9 | Work pack: email headers/signatures, quoted replies, chat handles/@mentions, attendee lists, HR forms, salary tables | DAT (data) then EXA | running (data built) | direct recall ≥99.5% and FPs −30% on work dev | parsing adds nothing over models | Baseline Standard on dev_work: direct 99.96, doc-direct 99.5, span P 70.2, FP/1k 11.0. v1 data is template-easy; harder v2 being built |
| H10 | Add openai/privacy-filter (Apache-2.0, verified on Hugging Face 2026-12-18; server-only) as a union detector and teacher | unassigned | proposed (critique needed) | >= +0.3 pt direct recall on pooled finance dev at <= 1.5x FP/1k and <= 2x server latency | < +0.1 pt, or > 3x latency | - |
| H11 | Entity-level (all mentions) recall is below per-span recall; better propagation closes it | EXA (metric) | proposed | gap >= 0.3 pt on dev and a propagation change closes >= half at <= +5% FP/1k | gap < 0.1 pt (metric adopted anyway) | - |
| H12 | Offline teacher (OPF and/or local Apache LLM) labelling synthetic work-pack text improves the distilled model | DAT + SUP (needs GPU OK) | proposed | >= +1 pt indirect recall and >= 10% fewer FPs on work dev, direct not lower | no gain after one round | - |
