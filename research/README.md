# redactd research program

Shared memory for the agent network. Read this file, LEDGER.md and DECISIONS.md at the start of every task; write
your results here before you finish. Plan: "redactd accuracy program: agent network plan" (Claude Docs).

Goal: a finance pack and a work pack (emails, chat, meeting notes, HR/employee records, salary tables, reviews) that
leave no direct identifier in the output and over-redact little, with a recall floor we can state with confidence.
Also: user-selectable redaction presets (e.g. names and addresses only, not dates).

## Team (smaller start, 18 Dec 2026)
| Agent | Branch it pushes to | Owns |
|---|---|---|
| Supervisor | claude/gracious-cori-wibqx2 (program branch) | LEDGER, DECISIONS, assignments, merges, digests |
| Scout | claude/research-scout | research/briefs/ |
| Experimenter A | claude/research-exp-a | H1 verifier, H6 calibration (then H2), research/experiments/ |
| Data engineer (+ interim evaluator) | claude/research-data; held-out sets ONLY on claude/research-heldout | data/, research/data/, research/evals/ |

Workers never push to main or to another worker's branch. The supervisor merges worker branches into the program branch.

## Protocol for every idea
1. Propose: add it to LEDGER.md with a keep bar and a kill bar, fixed before any run.
2. Critique: another agent writes the strongest objection / a cheaper test (in the EXP file or the brief).
3. Minimal experiment: DEV data only, one working session, written up as research/experiments/EXP-###.md
   (copy TEMPLATE.md) and one line per run appended to research/results.jsonl.
4. Decision: supervisor keeps / kills / parks it in DECISIONS.md. Kills are written up as carefully as wins.
5. Build: product code in both engines (redactd/post.py and apps/web/lib/redact.ts stay in step; tests pass).
6. Held-out check: only the evaluator, once per candidate, numbers only, in research/evals/.
7. The owner (the human) approves before anything merges to main or deploys.

## Hard rules (from the project owner; never relax them)
- No hosted LLM ever sees user data. Synthetic data you write yourself is fine.
- Shipped models: Apache-2.0 or MIT only. Never Piiranha. Qwen2.5-3B is non-commercial: excluded. Check NVIDIA gliner-PII's licence before shipping it.
- Held-out sets are never used for tuning: eval_gretel_fin_holdout (headline), eval_fin_holdout2, eval_nemotron_fin_structured,
  eval_gretel_en, eval_nemotron_med, plus every set on claude/research-heldout. Experimenters do not open them, not even to look.
- Dev sets (tune freely): eval_gretel_fin, eval_nemotron_fin, dev_nemotron_fin_structured, dev_nemotron_med, and new dev sets in data/.
- Recall first: no change may lose direct recall or leave an extra direct value in the output without the owner's approval.
- No document text in logs, errors, reports, commit messages or the ledger: numbers and short synthetic examples only.
- Paid services or paid compute (GPUs, hosted APIs) need the owner's OK first: ask the supervisor, don't spend.

## Lesson already learned (18 Dec 2026)
Shape filters tuned on dev looked like +10-15 pt precision at <1 pt recall; on held-out they cost up to 2 pt direct recall.
The Standard model files health conditions and drugs under DEMOGRAPHIC, so filtering DEMOGRAPHIC kills medical recall.
Prefer learned, calibrated components with pre-registered bars over hand rules read off dev errors.

## Tools already in the repo
- bench/devtools.py cache|eval: cache raw model findings on dev sets, then re-run post-processing in seconds.
- bench/score.py: entity recall @50/@90 by tier, char P/R/F1/F2, span precision, FPs per 1k chars, doc-level recall, type accuracy.
- bench/compare.py (+ --rescore) and bench/compare_report.py: side-by-side with Presidio, GLiNER variants, OpenMed.
- bench/gate.py --mode standard: the CI check (needs the models; this container's int8 maths differs slightly from CI).
- bench/hard20/: 20 hand-written adversarial cases (seen during development, not held-out).
