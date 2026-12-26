# B13 — H4 design: markup-name rule, party-vs-institution roles, measurement plan

Scout, 2026-12-18. This brief is for whoever implements H4. It builds on B10 (`research/data/field_dictionary.json`), DECISIONS 2026-12-18 (H4 is top priority; classify by role ancestor, not leaf) and `research/evals/baseline_dev_payments_struct.md`.
**Dev data only. No product code changed here. Numbers only, no document text.**

## 0. Where the false positives are (measured for this brief)

Script: `research/evals/b13_fp_sources.py`. I took the Standard pipeline's finalised spans on `dev_payments_struct` (200 docs, 294,422 characters), cached via `research/h1/cache_std.py`, and split every predicted span by where it sits.

| Class | Spans | Notes |
|---|---:|---|
| True positive, party gold | 3,265 | |
| True positive, institution gold | 1,065 | Becomes a false positive under party-only gold |
| **FP wholly inside a markup name** (XML element/attribute name, JSON key, CSV header cell, SWIFT/FIX/EDIFACT field tag) | **6,238** | 64% of all FPs |
| FP partly overlapping a markup name (e.g. a FIX tag glued to its value) | 129 | Fix by trimming, not dropping |
| Other FP (values) | 3,332 | ISO top leaves: code values, EndToEndId, amounts, MsgId, InstrId, AcctSvcrRef, LEI |

Three facts shape the design:

- **No gold span touches a markup-name token** (0 of 4,760). Never redacting tag/key names costs no recall on this set.
- **None of the 6,238 come from a real detection rule.**
  - 5,701 are model spans.
  - 537 come from `propagate_spans`: one model hit on a tag name such as `PstlAdr` is copied to every other occurrence of that tag.
  - So the markup rule must run **before propagation**, and propagation must not write into markup names.
- **The ISO 20022 root `xmlns` URN accounts for 128 FPs**, typed SECRET or DEMOGRAPHIC. It is an attribute value, not a name, but it is a fixed schema identifier.

The per-format breakdown is in §3. ISO 20022 alone has 5,533 markup-name FPs.

## (a) Markup rule: never redact tag and key names

### Rule

Once a document (or a block in it) is recognised as one of the formats below, the character ranges of its *names* form a **markup mask**. In `finalize`:

1. **Drop.** A non-rule span (model or propagated) lying wholly inside the mask is dropped.
2. **Trim.** A non-rule span partly overlapping the mask has the masked characters cut off and is kept if any value characters remain. This covers the 129 partial cases, e.g. the FIX `A467=` prefix glued to a value. It never drops value characters.
3. **Propagation.** `propagate_spans` skips any occurrence that falls inside the mask.
4. **Rules are untouched.** A rules-backed span is never dropped by the mask; on this set none fall inside it.
   - If a name token *is* matched by a direct rule (an email or IBAN used as a JSON key, say), the token is removed from the mask.
   - Recall-first wins over format purity.

### What is masked, per format

| Format | Recognised when | Masked (names only) |
|---|---|---|
| XML (ISO 20022, any XML) | Prolog `<?xml`, or ≥ 3 matched open/close element pairs in the block | Element names in `<X …>`, `</X>` and `<X/>`, but only when the element is closed or self-closing. Attribute names. Values of `xmlns`, `xmlns:*` and `xsi:schemaLocation`. Not element text, not other attribute values, not comments or CDATA |
| JSON / JSON-lines | The whole text (or each line) parses as JSON | Object keys. Not values. Not keys that a direct rule matches |
| CSV / TSV | ≥ 3 consecutive lines with the same delimiter count ≥ 2 | Header row cells (first row only), unless a cell matches a rule or the row looks like data (≥ 1 cell matched by any rule) |
| SWIFT MT | `{1:`/`{4:` blocks or `^:\d{2}[A-Z]?:` field lines | Block ids, field tags (`:59F:`), sub-field codes (`/ORDP/`, `?20`). Not field content |
| FIX | `8=FIX` start, SOH, `\|` or `^A` delimiters | Tag numbers and `=`. Not values |
| EDIFACT | `UNA`/`UNB`/`UNH`, segment terminator `'` | Segment tags (`NAD`, `MOA`) and qualifier codes in their documented positions (`NAD+BE`, `MOA+203`). Not data elements |
| NACHA, W-2/1099 text | — | Nothing. Positional formats have no names; their FPs are values (§3), for the role layer and a later never-redact list |

### Guardrails

These must become unit tests and adversarial fixtures before any metric is read:

- **Angle brackets in prose are not XML.** Email headers such as `Jane Doe <jane@x.io>`, or a name in brackets like `<Jane Doe>`, must not mask anything. That is why the "closed or self-closing element" and "≥ 3 pairs" tests exist.
- **HTML inside an email body is XML-like.** Masking tag names there is fine. Element *text* is never masked, so names in `<td>` stay visible to the model.
- **A person's name used as an element name or JSON key.** Examples: `<JaneDoe>…</JaneDoe>` in hand-made XML, or `{"Jane Doe": {...}}`.
  - Name rules do not fire on these, so the mask would hide them from the model.
  - Mitigation: mask only names that are in the B10 element/key vocabulary, or that the same document uses ≥ 2 times as a name. This keeps one-off person keys unmasked.
  - Measure both variants. The vocabulary-only variant is the safe default.
- **A CSV header row that is really data.** In a header-less file the first row is a person's record. The "row looks like data" test covers this. Add fixtures for header-less CSV.
- **Linear time.** Use a hand-written scanner with no backtracking regex, sized by the existing ReDoS test (`tests/test_redos.py`).

## (b) Party-vs-institution role classification

### Rule

Follow B10's nearest-ancestor rule. Each value region gets `role ∈ {party, institution, unknown}`, taken from structure only:

| Format | party | institution |
|---|---|---|
| ISO 20022 | Nearest role ancestor is `Dbtr`, `Cdtr`, `UltmtDbtr`, `UltmtCdtr`, `InitgPty`, `Ownr`, `DbtrAcct`, `CdtrAcct`, `RltdPties` | `DbtrAgt`, `CdtrAgt`, `IntrmyAgt1-3`, `InstgAgt`, `InstdAgt`, `Svcr`, `RltdAgts` |
| SWIFT MT | `50a`, `59a`; MT940 `:86:` `/ORDP/` `/BENM/` sub-fields | `51A`, `52a`–`57a` (incl. their account lines), `:25:` when the statement is a nostro |
| FIX | `448=` with `452=` PartyRole 3, 11, 12, 24, 36; `523=` with `803=` 2, 6, 7, 8, 9, 10 | `452=` 1, 4, 13, 17; `803=` 3, 5 |
| EDIFACT | `NAD` with a consumer qualifier where documented | `NAD` with `BY`/`SU`/`SH`/`DP`/`IV` for B2B messages; `FII` |
| NACHA | Entry detail: DFI account, individual id, individual name | File header origin/destination, batch company name/id, RDFI routing |
| W-2 / 1099 | Boxes e/f (employee), recipient block | Boxes b/c (employer EIN, name, address), payer block |
| CSV / JSON | Keys or columns in the B10 party vocabulary | Keys or columns in the institution vocabulary (`employer_*`, `bank_*`, `routing`, `bic`) |

- Free-text fields (`Ustrd`, `AddtlNtryInf`, `:70:`, `:72:`, `:86:` free text, FIX `58=`, `FTX`) are always `unknown` and always go to the model, whatever their ancestor.
- `unknown` is also the fallback for any element outside the tables.

### What the role does in the product

1. **It never drops anything by default.** Under today's taxonomy, BIC, routing number, employer EIN and bank address are direct, and the owner has not ruled otherwise. Recall-first therefore means institution values stay redacted.
2. **It fixes types.** The `iso20022_name` rule currently types a bank's `<Nm>` as NAME (direct). Under an institution ancestor it becomes ORG; under a party ancestor it stays NAME. This moves type accuracy (79.7 today) and the report, not recall.
3. **It adds one option, `institution_ids: "redact" | "keep"`, defaulting to `"redact"`.**
   - `keep` drops spans whose role is `institution`, whose source is a role-scoped rule or the model, and whose type is ORG, ADDRESS or FIN_ID/GOV_ID from the institution table.
   - Everything else stays redacted.
   - The default flips only if the owner rules institution identifiers non-personal (B10 taxonomy-conflict table). That ruling also changes gold, as §(c) explains.
4. **Spans gain a `role` field**, in Python `Span` and TS `Span`. `render` ignores it; the report and review UI can show it.

### Guardrails

- **Role never upgrades a drop.** Only the explicit `keep` option removes spans, and never under a `party` or `unknown` role.
- **Bad nesting.** On malformed or truncated XML, an unclosed role ancestor yields `unknown` for everything below it. Never guess `institution`.
- **A person in an institution slot.** For example, a private individual appears as `InitgPty` acting for a company. That is still `party` by the table, which is the safe direction.

## (c) Measurement plan

**Data.** `data/eval/dev_payments_struct.jsonl`: 200 docs, 17 doc types, every gold span carrying `role`.

**Regression sets** (direct recall must not drop): all other dev sets. These are eval_gretel_fin, eval_nemotron_fin, dev_nemotron_fin_structured, dev_nemotron_med, dev_work, dev_work_hard, dev_finance_v2 (which holds ISO XML) and dev_finance_hard.

**Held-out.** The held-out twin on `claude/research-heldout` is scored once, after the design is frozen, by the supervisor or data engineer. The implementer never opens it.

**Harness.** `data/tools/run_baseline.py --mode standard` already prints the "By role" and "Scored both ways" tables. Add the H4 options as flags and keep everything else identical.

### Configurations

Score each configuration against **both** golds.

| ID | Markup rule | Role retype | `institution_ids` |
|---|---|---|---|
| M0 | – | – | redact (baseline) |
| M1 | on (vocabulary-only variant) | – | redact |
| M1b | on (≥ 2-uses variant) | – | redact |
| M2 | – | on | redact |
| M3 | on | on | redact |
| M3k | on | on | **keep** |

### Golds

- **All gold** is today's taxonomy: institution values are gold.
- **Party-only gold** treats institution values as not personal: they leave the gold, and redacting them counts as an FP.

M3k is only meaningful under party-only gold. Under all gold it *must* show the institution recall loss, and the report states it as such.

### What to report

For every configuration × gold, and per doc type:

- direct @50/@90, party-role direct @50/@90, all-mentions direct recall, doc-direct;
- indirect @50/@90;
- char P, span P, FP/1k, type accuracy;
- the leak search (gold direct values still in output; baseline 14/2,730);
- institution spans redacted (direct and indirect).

### Ceilings from §0

These are simple span-count arithmetic, not a run, and are useful as a sanity check:

| | All gold: span P | All gold: FP/1k | Party-only: span P | Party-only: FP/1k |
|---|---|---|---|---|
| M0 (baseline as measured) | 30.8 | 32.6 | 23.1 | 36.2 |
| M1 ceiling (all 6,238 markup FPs gone) | ≈ 56 | ≈ 12 | ≈ 42 | ≈ 15 |
| M3k ceiling (also institution spans unredacted) | (recall loss, see above) | – | ≈ 49 | ≈ 12 |

- The remaining FPs (≈ 3.3k) are values: codes, protocol refs, amounts, LEI, positional NACHA, W-2 and MT940 fields.
- Those are a later step: B10's `never_redact` value list, behind its own flag and measured separately. They are out of scope for (a) and (b).

### Pass / fail

| Check | Pass condition |
|---|---|
| Direct recall, party role | No loss at @50 or @90 on any configuration except M3k, on dev_payments_struct and every regression set |
| Leak search | Not above 14 |
| doc-direct | ≥ 94.5 |
| Adversarial fixtures from (a) | All pass, both pipelines |
| LEDGER H4 target | "Precision +10 pt on structured dev" is judged on M3 under all gold. "Indirect +2 pt" will likely need field typing on NACHA (indirect @50 is 71.4 there), which this brief does not cover |

**Before/after diffs:** count-only per doc type, no text, in `research/evals/`.

## Browser / server parity (post.py ↔ redact.ts)

- **One scanner, two ports, one data table.**
  - Write the scanner as plain character-level code in `redactd/structure.py` and `apps/web/lib/structure.ts`.
  - Do not use `xml.etree`/`json` in Python or `DOMParser` in the browser. DOMParser is missing in Web Workers, and the two parsers differ on malformed input. `JSON.parse` vs `json.loads` also differ on duplicate keys and big numbers.
  - The scanner's job is token boundaries, not a real parse.
- **Generated vocabulary.**
  - Generate the vocabulary (element names, role ancestors, FIX role codes, CSV/JSON key lists) from `research/data/field_dictionary.json` into `apps/web/lib/structure.generated.json`.
  - Follow the `rules.generated.json` pattern: a `python -m redactd.structure --export` command and a staleness check in CI.
- **Pipeline order** (identical on both sides): trim/snap → **markup mask drop/trim** → drop_unsupported → merge → filters → **propagate (mask-aware)** → close_leaks → terms → **role retype / `institution_ids`** → keep_last4 → final trim.
- **Parity test.** Extend `tests/test_rule_parity.py` (via `apps/web/scripts/parity.ts`) to compare:
  - the mask ranges;
  - the role per span;
  - final spans, rendered output and leak check;
  - across all fixtures, all eval docs (dev_payments_struct included) and the new adversarial fixtures.

  Offsets are code points in Python and UTF-16 in JS. Reuse `convertOffsets`. Add astral-character cases inside XML text and JSON keys.
- **Options parity.** Add `institution_ids` to both `Options` types, `TS_OPTS` in the parity test and an `OPTION_SETS` entry.

## Open questions for the owner

1. **Are institution identifiers personal data?** This covers BIC, routing/ABA, employer EIN, bank addresses and nostro accounts. It decides the `institution_ids` default and the gold. Until then H4 ships with `redact`.
2. **Is the vocabulary-only mask acceptable?** It is safe, but it misses non-financial XML and JSON vocabularies. The alternative is the ≥ 2-uses variant: better coverage, and a small risk with person-named keys. Decide after the M1 vs M1b numbers.
