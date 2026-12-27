# Hard-20: redactd vs Presidio on 20 hand-written hard cases

`cases.py` holds 20 short, deliberately difficult texts (all values fictional) with an answer key:
items that must be redacted and "traps" that must stay visible. Judgement calls are in neither list.
`run.py` scores redactd through the live API (Standard and Thorough; case 4 also with Medical) and
Presidio locally (default `AnalyzerEngine`, spaCy `en_core_web_lg`):

    python3 bench/hard20/run.py bench/hard20      # writes bench/hard20/results.json

A must-redact item counts as caught when at least half of its characters are covered.
A trap counts as hit when any of its characters are covered.

## Results, 18 Dec 2026 (live API, Presidio 3.8.21)

| | Must-redact items caught (of 119) | Traps hit (of 63) | False-positive spans (traps included) |
|---|---:|---:|---:|
| Presidio (default) | 69 (58%) | 12 | 15 |
| redactd Standard | 117 (98%) | 45 | 75 |
| redactd Thorough | 117 (98%) | 48 | 80 |

"False-positive spans" counts every span that overlaps no must-redact item and no judgement call.
This is a small hand-built set written to be hard, not a benchmark; see `bench/out/report.md` for those.
