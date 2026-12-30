# Research ledger

Status: proposed / critiqued / running / kept / killed / parked. Bars are fixed before the experiment runs.
Owner abbreviations: SUP supervisor, SCO scout, EXA experimenter A, DAT data engineer.

| ID | Hypothesis | Owner | Status | Keep if (dev) | Kill if | Latest result |
|---|---|---|---|---|---|---|
| H1 | Second-stage verifier un-redacts low-risk false positives (finding + ±64 chars context); never drops rule/checksum-backed direct identifiers | EXA | KILLED | ≥40% FP spans removed at ≤0.1 pt direct and ≤0.3 pt indirect recall lost | <20% removed at that cost | – |
| H2 | Adversarial loop: mine verifier errors, generate look-alikes, retrain; attacker tries re-identification | EXA (after H1) | DROPPED (no verifier after H1 kill) | ≥10% relative gain in FPs removed, no recall loss | no gain after 2 rounds | – |
| H3 | Retrain Standard model with separate HEALTH label + field-name negatives | SUP (needs GPU OK) | parked | DEMOGRAPHIC FPs −50% at equal recall | < −20% | – |
| H4 | Structure-aware parsing (CSV/JSON/XML/key-value/EDI/FIX/SWIFT) types values by field name | EXA | KEEP (held-out confirmed, merged); indirect part split off as H4b | indirect +2 pt and precision +10 pt on structured dev | under half of that | EXP-003 M3: span P 31.0→56.9, FP/1k 32.2→11.0, recall unchanged, leaks 14→10; indirect +0 (needs NACHA/W-2 field typing) |
| H5 | Finance document-type router with per-type checks | unassigned | proposed | router acc ≥95% and per-type beats global | acc <90% | – |
| H6 | Conformal calibration of per-type thresholds gives a recall floor with stated confidence | EXA | PARKED | coverage holds in ≥19/20 random dev splits | coverage fails or precision collapses | – |
| H7 | Small local Apache/MIT LLM resolves the hardest ambiguous findings | unassigned | proposed | +5 pt F2 on those over H1 within 1 s/doc | >2 s/doc or no gain | – |
| H8 | Redaction presets (Everything / People only / Financial identifiers only / Custom) with per-preset recall | builder (later) | proposed | per-preset recall meets targets | – | – |
| H9 | Work pack: email headers/signatures, quoted replies, chat handles/@mentions, attendee lists, HR forms, salary tables | DAT (data) then EXA | running (data built) | direct recall ≥99.5% and FPs −30% on work dev | parsing adds nothing over models | Baseline Standard on dev_work: direct 99.96, doc-direct 99.5, span P 70.2, FP/1k 11.0. v1 data is template-easy; harder v2 being built |
| H10 | Add openai/privacy-filter (Apache-2.0, verified on Hugging Face 2026-12-18; server-only) as a union detector and teacher | unassigned | proposed (critique needed) | >= +1 pt indirect recall (pooled finance dev or work dev) at <= 1.3x FP/1k and <= 2.2x latency (revised after critique: direct has only 4 misses in 3,195, ceiling +0.13 pt) | < +0.3 pt indirect, or > 3x latency | OPF int8 ONNX 299 ms/1k chars at 4 threads, 2.1 GB RSS; ~2x pipeline slowdown |
| H11 | Entity-level (all mentions) recall is below per-span recall; better propagation closes it | EXA (metric) | proposed | gap >= 0.3 pt on dev and a propagation change closes >= half at <= +5% FP/1k | gap < 0.1 pt (metric adopted anyway) | - |
| H12 | Offline teacher (OPF and/or local Apache LLM) labelling synthetic work-pack text improves the distilled model | DAT + SUP (needs GPU OK) | proposed | >= +1 pt indirect recall and >= 10% fewer FPs on work dev, direct not lower | no gain after one round | - |
| H13 | Recall on hard workplace/finance text: rules + propagation for UK NI numbers, obfuscated emails ("x at y dot com"), identifiers wrapped across lines/messages, masked SSNs, spaced/international phones, initials and nicknames linked to a full name | EXA (EXP-005, H13-a) | proposed | doc-level direct recall on dev_work_hard >= 95% (from 83.5) and dev_finance_hard >= 98% (from 95.5), FP/1k not up more than 10% | doc-level gain < 3 pt | Baseline at 78791e9: dev_work_hard doc-direct 83.5, dev_finance_hard 95.5 |
| H4b | Field-name typing for NACHA fixed-width and W-2/1099 boxes raises indirect recall on structured payments | EXA | KEEP (held-out confirmed, merged) | indirect +2 pt on dev_payments_struct, no direct loss | < +0.5 pt | split from H4 (EXP-003) |
| R1 | A second look at each line on its own, keeping only findings scoring >= 0.93, catches values the whole-document pass misses | SUP | KEEP on dev (not yet in the product, not yet run on held-out) | misses (direct+indirect) -20% with false spans +<=5% | under that | Fresh dev slice (8 sets, docs 40-100): misses 21 -> 14, direct @90 14 -> 7, false spans +3.1%. Costs about 2.3x model time |
| R2 | A second pass over Title-cased text catches names written in capitals or lowercase | SUP | KILLED | same as R1 | | No change in misses on 8 dev sets x 40 docs |
| R3 | A second pass with found values blanked out catches the rest | SUP | KILLED | same as R1 | | Indirect misses 13 -> 11, false spans +12% |
| R4 | Removing likely teacher false alarms from the distillation labels (bench/clean_distill.py) cuts over-redaction | SUP | running | false spans -15% on dev with direct recall not lower and indirect within 0.5 pt | under -5%, or direct recall lower | |

