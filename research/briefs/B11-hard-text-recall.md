# B11 — Raising recall on hard workplace text (H13 prep)

**Status:** research only. No product code was changed.
**Data used:**
- dev only: `dev_work_hard` and `dev_finance_hard`, both synthetic.
- My own synthetic strings, written for this brief.
- No held-out set was opened.

The numbers in this brief are counts. Short examples are my own synthetic strings, not dev text.

## 1. Where the misses actually are (measured, Standard mode)

I ran the shipped pipeline (`bench/report.py` `_init`/`_run`, Standard mode, 1 thread per worker) on both dev hard sets. Each missed direct span was bucketed by the *form* the generator wrote. Forms are derived from the shape of the gold value; only counts were kept.

"Miss@50" means less than half of the span's characters were redacted. Doc-direct (the H13 metric) counts a document as failed if any direct span misses @50.

**dev_work_hard:** 200 docs, 2,886 direct spans; 33 docs fail doc-direct (baseline 83.5%).

| Gold label / form | n | miss@50 | miss@90 | docs with a miss@50 |
|---|---:|---:|---:|---:|
| name: bare initials "JD" | 155 | 19 | 19 | **12** |
| national_id: UK NI number wrapped across a line | 52 | 15 | 34 | **8** |
| phone: digit-by-digit spaced "4 1 5 5 …" | 15 | 6 | 9 | **6** |
| first_name: single token, incl. nicknames | 653 | 4 | 4 | 3 |
| name: ALL-CAPS full name | 56 | 3 | 4 | 3 |
| user_name | 431 | 5 | 16 | 1 |
| name: dotted initials "J.D." | 166 | 1 | 22 | 1 |
| email: obfuscated ("x at y dot z") | 57 | 0 | **45** | 0 |
| ssn: wrapped across a line | 47 | 0 | 10 | 0 |
| name: "Last, First" | 188 | 0 | 7 | 0 |
| national_id: UK NI number on one line | 20 | 0 | 1 | 0 |

**dev_finance_hard:** 200 docs; 9 docs fail (baseline 95.5%).

| Gold label / form | n | miss@50 | miss@90 | docs with a miss@50 |
|---|---:|---:|---:|---:|
| phone: digit-by-digit spaced | 10 | 5 | 9 | **5** |
| name: bare initials | 43 | 2 | 2 | 2 |
| first_name | 358 | 1 | 1 | 1 |
| name: dotted initials | 44 | 1 | 5 | 1 |
| email: obfuscated | 74 | 0 | **45** | 0 |

What the tables say:

- Three forms explain most doc-direct failures on work text: bare initials, wrapped NI numbers and spaced phones. They sum to 26 doc-misses on work, but some documents have more than one, so the distinct number of documents is lower. On finance, spaced phones dominate.
- Obfuscated emails never fail @50 but fail @90 about 70% of the time. They matter for direct@90 and for leaking the shape of the address, not for doc-direct.

**Probe of the shipped pipeline on my synthetic strings.** These show the mechanism:

- **Obfuscated emails.** `jane.doe at example dot com` comes back as two spans: NAME `jane.doe` and CONTACT `example dot com`. The ` at ` between them stays in the output; hence the @90 misses. The bracketed and `(at)` forms come back as one CONTACT span.
- **Digit-spaced phones.** In Standard mode, `4 1 5 5 5 5 0 1 2 3` is tagged CONTACT on the first digit only. Thorough mode (GLiNER) gets the whole run.
- **Wrapped identifiers.** A wrapped SSN (`123-45-\n6789`) is caught by rules. A wrapped card number and an NI number wrapped at a space are caught by the distilled model in these short contexts. On dev the NI misses are context-dependent; the model's confidence drops.
- **Initials.** Bare initials are caught by the model when they stand alone. The propagation code in `redactd/post.py:231` (`name_variants`) derives initials and "F. Last" from a detected name. It splits the name into parts in written order, so:
  - for "Doe, Jane" it derives "DJ" and "D. Jane", not "JD" and "J. Doe";
  - it has no dotted form "J.D.".

  This is a likely cause of the bare-initials misses. It is a hypothesis, not yet measured.

## 2. What existing tools do

| Tool | Licence | Obfuscated email | Spaced / international phone | Wrapped identifiers | UK NI number | Initials, nicknames, "Last, First" |
|---|---|---|---|---|---|---|
| **Presidio** 2.2.366 (installed here; source read) | MIT (wheel metadata) | No. `EmailRecognizer` is a plain `local@domain` regex. In my probe, `jane.doe at example dot com` gave only a URL hit on a fragment. | `PhoneRecognizer` wraps `phonenumbers.PhoneNumberMatcher` (Apache-2.0) at leniency 1, regions US, GB, DE, FR, IL, IN, CA, BR. It found the digit-spaced, slash and `+44` forms in my probe (score 0.4). | No. Patterns use `\b` and single spaces. A wrapped NI number and a wrapped SSN gave no hit. | `UkNinoRecognizer`: regex allowing optional single spaces, with HMRC-invalid first/second letters and BG/GB/NK/KN/NT/TN/ZZ prefixes excluded, last letter A–D, score 0.5. Context words: "national insurance", "ni number", "nino". **Not in the default registry**; you must add it. | No coreference. Each mention is scored by spaCy NER independently. Context enhancement (`LemmaContextAwareEnhancer`, 5 words before, 0 after) only boosts the scores of pattern hits. |
| **Philter** (Norgeot et al. 2020, *npj Digit Med* 3:57) | Paper CC BY 4.0. Code BSD-3-Clause per GitHub search metadata (not opened). | Regex only, as far as the paper describes | Regex | Not described | n/a (US clinical) | Not described. The design is "overlapping pipeline of pattern matching, statistical modelling, blacklists and whitelists". It reports recall 99.46% (UCSF) and 99.92% (i2b2 2014). |
| **MIT deid / PhysioNet** (Neamatullah et al. 2008, *BMC MIDM* 8:32) | Open-source per the paper | — | regex | — | — | Uses a **per-record list of the patient's own names, matched directly everywhere in the note**, plus generic name lists. "No patient names were missed in either corpus." This is the closest published precedent for redactd's propagation. |
| **GLiNER PII** (`knowledgator/gliner-pii-base-v1.0`, shipped in Thorough) | Apache-2.0 (HF API) | Partial; same split as the distilled model | Caught the digit-spaced phone in my probe | Model-dependent | Model-dependent | Mention-level only; no linking |
| **OpenMed PII** (`OpenMed/OpenMed-PII-*`, token classifiers) | Apache-2.0 (HF API) | — | — | — | — | Mention-level only. Trained on `nvidia/Nemotron-PII` and evaluated on its test split, so their numbers are not comparable with ours (see the earlier contamination note). |
| **Microsoft Purview** sensitive info type "U.K. national insurance number" | Commercial | — | — | — | Two patterns: compact, or letter pairs separated by spaces. Prefix and suffix letters validated. Without a keyword the match is medium confidence; a keyword from `Keyword_uk_nino` within 300 characters raises it to high (page opened, learn.microsoft.com). | — |

**Coreference for de-identification.**
- I found no paper that evaluates "propagate a detected name to its other surface forms" as a de-identification method.
- The clinical coreference literature handles person mentions, but for information extraction, not redaction. Example: Jindal, Roth & Gunter, "Joint Inference for End-to-End Coreference Resolution for Clinical Notes", BCB 2014; PDF opened.
- The closest precedent is the per-record name list in MIT deid.
- So redactd's existing `propagate_spans` (exact value, parts, caps, initials, handles) is already ahead of the open tools. The gaps are in its variant generator, not in the idea.

**Obfuscated emails.**
- The literature is about harvesting and phishing, not redaction. Shue et al. (CEAS 2009; PDF opened) found that "even simple email obfuscation approaches are still sufficient today to prevent spammers from harvesting emails".
- Amsalem & Berger (NDSS MADWeb 2026; PDF opened) show that LLMs can de-obfuscate "name at domain dot com" forms for 40–74% of 100 researchers, depending on the model.
- Implication for redactd: leaving ` at ` and the domain visible gives a cheap de-obfuscation target. The whole span should be one CONTACT span.

**UK NI number format (primary source).** HMRC NIM39110 (gov.uk, opened):
- 2 letters, 6 digits, a final letter that is always A, B, C or D.
- Prefixes are allocated one at a time.
- The example "QQ 12 34 56 A" is for illustration only.
- The full prefix list (NIM39115) is withheld under FOI exemptions. So an exclusion list like Presidio's is the best available; it cannot be an allow-list.

## 3. Methods, cheapest first

All of these are rules or post-processing: CPU, no new model, no licence issue.

1. **One-span obfuscated email rule.**
   - Pattern: `local␣?(at|[at]|(at)|AT|@)␣?host(␣?(dot|[dot]|(dot)|.)␣?label)+`.
   - Constraints: tld from a short list or 2–6 letters; local part ≥ 2 characters.
   - Output: a single CONTACT span. Alternatively, a post-merge that joins NAME/CONTACT spans separated only by ` at ` / ` dot `.
   - Target: the 90 @90 misses.
   - FP risk: ordinary prose like "meet at noon dot …" is rare. Requiring a dot-word plus a TLD makes it low.
2. **Line-break-tolerant matching.**
   - Run digit and ID rules on a normalised copy in which `\s*\n\s*` inside a candidate run (digit, letter-digit) is collapsed. Keep an offset map back to the original, as the existing `put_split`-style gold spans include the break.
   - Covers wrapped NI numbers, SSNs, cards and IBANs.
   - A simpler variant: allow `(?:[ \-]|\s*\n\s*)` between groups in the NINO, SSN and card regexes.
3. **UK NI number rule.**
   - HMRC structure plus the Presidio exclusion list.
   - Allow a space or line break between pairs.
   - Optionally require a keyword ("NI", "NINO", "national insurance") within N characters when there is no space-pair formatting.
   - Today unwrapped NI numbers are caught by the model, sometimes typed FIN_ID. A rule makes them deterministic and correctly typed GOV_ID.
4. **Spaced-phone rule.**
   - Runs of 10–15 single digits separated by single spaces, validated with `phonenumbers` (Apache-2.0, already a Presidio dependency, installable).
   - Or simply require 10–11 digits plus a phone keyword nearby ("call", "phone", "mobile", "on").
5. **Fix the name-variant generator** (`name_variants`):
   - Detect "Last, First" (comma after the first token) and reorder before deriving initials and "F. Last".
   - Add dotted initials "J.D." and "J. D.".
   - Add nickname candidates as *prefix* matches: a capitalised token of 3–5 letters that is a prefix of a detected first name, optionally plus `i`/`y`/`ie`.
   - Restrict nicknames to tokens not in `_COMMON` and not sentence-initial words found in a dictionary. Nicknames are the riskiest item for FP; measure separately.
6. **Doc-level "same person" propagation across messages.**
   - Already done within a document. Email threads in the hard sets are one document, so no cross-document state is needed.

Not recommended for H13:
- A neural coreference model (e.g. spaCy's experimental coref, or AllenNLP): a new dependency, slower, and published systems target pronouns, not initials.
- Any LLM de-obfuscation: hosted LLMs are excluded; local LLMs are out of budget.

## 4. Cheapest experiment

**H13-a: "rules + variants", one branch, CPU only, under an hour of compute.**

- **Arm 0:** shipped pipeline (Standard). Baseline: work doc-direct 83.5, finance 95.5.
- **Arm 1:** items 1–4 (email one-span, wrap-tolerant ID rules, NINO, spaced phone).
- **Arm 2:** Arm 1 plus item 5 without nicknames (Last-First reorder, dotted initials).
- **Arm 3:** Arm 2 plus nickname prefix propagation.

Measure on `dev_work_hard` and `dev_finance_hard`:
- doc-direct
- direct@50 and @90
- FP/1k chars

FP guard sets: `dev_work`, `dev_finance_v2`, `eval_gretel_fin`, `eval_nemotron_fin`. These are dev sets, not hard ones; they check that FP/1k does not rise more than 10%, per the H13 kill rule.

Report a per-form table like section 1, so each change's effect is attributable.

**Upper bound from section 1:** fixing bare initials, wrapped NI numbers and spaced phones touches at most 26 of the 33 failing work docs. Doc-direct cannot exceed about 96.5% (193/200) from those alone, and overlap makes it lower. Reaching the ≥ 95% target therefore needs most of those three fixed. The finance target (≥ 98%, i.e. ≤ 4 failing docs) mainly needs the spaced-phone fix: 5 of 9 failing docs.

Thorough mode already catches spaced phones (GLiNER). An alternative to item 4 is to make that one GLiNER label available in Standard mode. That costs model time (about 0.26–0.73 s per 1k characters measured in the earlier critique). A rule is cheaper.

## Sources opened

- Presidio analyzer 2.2.366 source, installed wheel. Files: `uk_nino_recognizer.py`, `email_recognizer.py`, `phone_recognizer.py`, `lemma_context_aware_enhancer.py`. Licence MIT per wheel metadata.
- Presidio supported entities (docs moved): https://data-privacy-stack.github.io/presidio/supported_entities/
- HMRC NIM39110, "What a NINO looks like": https://www.gov.uk/hmrc-internal-manuals/national-insurance-manual/nim39110
- Microsoft Purview, UK NI number SIT definition: https://learn.microsoft.com/en-us/purview/sit-defn-uk-national-insurance-number
- Norgeot et al. 2020, Philter (PMC7156708, via NCBI efetch): https://pmc.ncbi.nlm.nih.gov/articles/PMC7156708/
- Neamatullah et al. 2008, deid (PMC2526997, via NCBI efetch): https://pmc.ncbi.nlm.nih.gov/articles/PMC2526997/
- Jindal, Roth, Gunter, BCB 2014: https://cogcomp.seas.upenn.edu/papers/p192-jindal.pdf
- Shue et al., CEAS 2009: https://web.cs.wpi.edu/~cshue/research/ceas09.pdf
- Amsalem & Berger, NDSS MADWeb 2026: https://www.ndss-symposium.org/wp-content/uploads/madweb2026-20.pdf
- Hugging Face API model metadata (licence fields):
  - `knowledgator/gliner-pii-base-v1.0` (apache-2.0)
  - `urchade/gliner_multi_pii-v1` (apache-2.0)
  - `nvidia/gliner-PII` (other)
  - `OpenMed/OpenMed-PII-SuperClinical-Large-434M-v1` and `OpenMed/OpenMed-PII-BiomedBERT-Base-110M-v1` (apache-2.0; dataset nvidia/Nemotron-PII)
- `phonenumbers` 9.0.45 wheel metadata: Apache-2.0.

**Not verified:** the Philter code licence (BSD-3-Clause per search-result metadata; repository not opened, because GitHub access in this session is scoped to the redactd repo).
