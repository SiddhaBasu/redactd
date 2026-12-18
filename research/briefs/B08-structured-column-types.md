# B08 · Structure-aware detection: typing values by field/column name

**Supports H4.** Scout, 2026-12-18.

## What it is
In CSV/JSON/XML/key-value/EDI/FIX/SWIFT, the field name says what the value is (`iban`, `emp_name`, `:59:`,
tag 448). Parse the structure, classify each field (name + a sample of values + neighbouring fields), then mark
every value under a sensitive field — including values a text model would never flag (short IDs, bare numbers).
Literature calls this *semantic column type detection*.

## Evidence (pages opened)
| Source | Result |
|---|---|
| [Sherlock (arXiv 1905.10688, KDD 2019)](https://arxiv.org/abs/1905.10688) | Column-type classifier over **values** (1,588 statistical/character/embedding features); 686,765 VizNet columns, 78 DBpedia types matched to headers (headers used only as labels); support-weighted F1 **0.89**, beating dictionary and regex baselines. |
| [Sato (arXiv 1911.06311, VLDB 2020)](https://arxiv.org/abs/1911.06311) | Adds table context (topic model + structured prediction over columns): support-weighted F1 0.925, macro F1 0.735 — the macro gap shows rare types stay hard. |
| [GitTables (arXiv 2106.07258)](https://arxiv.org/abs/2106.07258) | 1M relational tables from GitHub, columns annotated with Schema.org/DBpedia types; used to train type detectors. Per-table licences vary by source repo (not checked). |
| [AdaTyper (arXiv 2311.13806)](https://arxiv.org/abs/2311.13806) | Hybrid rules + light model, adapts to new types with weak supervision: average precision ≈ 0.6 after 5 examples, beating user-written regex/dictionaries. Supports "lexicon first, learn the residue". |
| redactd held-out structured numbers ([bench/out/report.md](../../bench/out/report.md)) | `eval_nemotron_fin_structured`: direct ≥50 99.9 %, but **indirect 94.0 %** and precision 69.5 % raw — the indirect gap is where field names should help most. |

I found **no published benchmark for PII detection by column name** (searched; the search summary agreed). The
column-typing papers use values, not names, as features; for PII, names are usually the stronger signal and values
the check.

## Design for redactd
1. Detect structure cheaply (JSON/CSV sniffers, `key: value` and `key=value` lines, FIX `tag=`, SWIFT `:tag:`).
2. Field classifier = **lexicon first** (`redactd/lexicon.py` gets a field-name → type table: normalise case,
   separators, abbreviations: `dob`, `ssn`, `acct_no`, `bene_name`), then values as confirmation (rules/checksums,
   model scores averaged over the column). A tiny learned classifier only if the lexicon misses on dev.
3. Recall-first rule: a sensitive field name with *any* value → redact the value; a non-sensitive name never
   *removes* a model finding (only lowers it to "verify", H1).
4. Presets (H8) map cleanly: field types are already coarse types.
5. Must be mirrored in `apps/web/lib/redact.ts`; keep it deterministic (lexicon + regex) for parity.

## Licences
Methods only. No third-party code needed. Sherlock/Sato code exists (not checked); not needed.

## Cheapest experiment
On `dev_nemotron_fin_structured`: count indirect misses whose value sits under a `key: value` / column header that
a 50-entry field-name lexicon would classify as sensitive. That upper bound (minutes to compute, no product code)
says whether H4's keep bar (+2 pt indirect) is reachable at all. If the bound is < 2 pt, park H4.
