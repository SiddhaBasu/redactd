# Datasets

| Name | Split | Pack | Docs | Source / how made | Licence | Location |
|---|---|---|---|---|---|---|
| eval_gretel_fin | dev | finance | 200 | Gretel synthetic finance | see data/README | data/eval/ |
| eval_nemotron_fin | dev | finance | 300 | NVIDIA Nemotron-PII | see data/README | data/eval/ |
| dev_nemotron_fin_structured | dev | finance | 200 | NVIDIA Nemotron-PII | see data/README | data/eval/ |
| dev_nemotron_med | dev | medical | 200 | NVIDIA Nemotron-PII | see data/README | data/eval/ |
| dev_work | dev | work | 200 | our generator `data/tools/gen_work.py`, seed 20261218 (details below) | Apache-2.0 (ours) | data/eval/ |
| dev_finance_v2 | dev | finance | 200 | our generator `data/tools/gen_finance.py`, seed 20261219 (details below) | Apache-2.0 (ours) | data/eval/ |
| heldout_work | held-out | work | 200 | separate generator, seed 7310442 | Apache-2.0 (ours) | claude/research-heldout only |
| heldout_finance_v2 | held-out | finance | 200 | separate generator, seed 5582913 | Apache-2.0 (ours) | claude/research-heldout only |
| dev_work_hard | dev | work | 200 | our generator `data/tools/gen_work_hard.py`, seed 20261220 (v2 hard) | Apache-2.0 (ours) | data/eval/ |
| dev_finance_hard | dev | finance | 200 | our generator `data/tools/gen_finance_hard.py`, seed 20261221 (v2 hard) | Apache-2.0 (ours) | data/eval/ |
| heldout_work_hard | held-out | work | 200 | separate generator, seed 9047113 (v2 hard) | Apache-2.0 (ours) | claude/research-heldout only |
| heldout_finance_hard | held-out | finance | 200 | separate generator, seed 3316580 (v2 hard) | Apache-2.0 (ours) | claude/research-heldout only |
| dev_payments_struct | dev | finance (structured payments) | 200 | our generator `data/tools/gen_payments_struct.py`, seed 20261222 (H4; every span has a `role`) | Apache-2.0 (ours) | claude/research-data |
| heldout_payments_struct | held-out | finance (structured payments) | 200 | `data/tools/heldout/gen_payments_struct_ho.py`, seed 4471209 (H4) | Apache-2.0 (ours) | claude/research-heldout only |
| (other held-out sets) | held-out | – | – | listed in research/README.md | – | never opened by experimenters |

## Synthetic work and finance evaluation sets (data engineer, Dec 2026)

### How the sets were made

- **Synthetic only.** Every document is assembled by a Python generator from hand-written templates plus seeded random
  values (`random.Random(seed)`). No hosted LLM, no real people, no scraped data. Names, companies, streets and banks
  are invented; any match with a real person or organisation is coincidental. Checksummed identifiers are generated
  valid (Luhn cards, ABA routing numbers, IBAN mod-97) so checksum rules behave as on real data.
- **Gold offsets by construction.** `data/tools/synth_common.Doc` records a span at the moment a value is written and
  `Doc.build()` asserts `text[start:end] == value` for every span. `data/tools/validate_eval.py` re-checks every file
  from the outside: unique ids, offsets in range, no outer whitespace, label in `redactd.coarse.COARSE`, tier equals
  `bench/taxonomy.tier(label)`, no overlapping spans, and every other whole-word occurrence of a gold direct value
  (≥4 chars) is also gold. All four sets pass.
- **Dev vs held-out separation.** Held-out sets use *separate generator files* with *different templates/layouts*,
  *different seeds*, and the *other half* of every value pool (pools are split by index parity in `synth_common.Pools`).
  Measured overlap of gold name / company / street / email values between each dev set and its held-out twin: 0.
  Held-out generators and files exist only on `claude/research-heldout` (never merged).
- Row format as the existing sets: `{id, source, domain, fmt, doc_type, text, spans:[{start, end, label, tier}]}`.
- Rebuild: `python data/tools/gen_work.py`, `python data/tools/gen_finance.py` (dev); on the held-out branch
  `python data/tools/heldout/gen_work_ho.py`, `python data/tools/heldout/gen_finance_ho.py`. Output is byte-identical
  for a given seed. Counts: `python data/tools/label_stats.py <files>`.

### Gold label policy (decisions)

Follows the existing sets (Nemotron/Gretel conventions and `bench/taxonomy.py` tiers).

| Gold? | What | Label (tier) |
|---|---|---|
| yes | full names; a first or last name written alone ("Hi Priya,", "ask Okafor") | name / first_name / last_name (direct) |
| yes | chat handles, logins, @mentions (gold excludes the `@`) | user_name (direct) |
| yes | emails, phones, street lines | email / phone_number / street_address (direct) |
| yes | employee / payroll numbers | employee_id (direct) |
| yes | SSNs (also masked `XXX-XX-1234` and last-4 when labelled as SSN), UK NI numbers | ssn / national_id (direct) |
| yes | EINs, VAT IDs, state employer IDs | tax_id (direct) |
| yes | dates of birth | date_of_birth (direct) |
| yes | bank accounts, loan and brokerage account numbers (masked too), IBAN, BIC, ABA routing / UK sort code, card numbers (masked too), CVV | account_number / iban / swift_bic / bank_routing_number / credit_debit_card / cvv (direct) |
| yes | customer / member IDs; insurance policy numbers (they identify the policyholder) | customer_id (direct); health plan member IDs → health_plan_beneficiary_number |
| yes | passwords, IPs, MACs, device serial numbers, VINs, plates, passport and licence numbers | (direct) |
| yes | company names (employer, client, vendor, bank, payer) | company (indirect) |
| yes | city, state, postcode, country | (indirect) |
| yes | a **named person's** job title (signature, HR record, org chart) | occupation (indirect) |
| yes | employment status, gender, age, ethnicity in HR records | (indirect) |
| yes | **every specific calendar date and clock time**, including meeting dates, due dates, trade dates; email/chat timestamps | date / time / date_time (indirect) |
| no | salary, bonus, equity, balances, amounts, rates, ratings, levels/grades | – |
| no | team / department names, product and project codenames, meeting-room names | – |
| no | ticket, case, claim, invoice, PO, order, trade, message, batch, end-to-end and screening references; cost centres; asset tags; hostnames | – |
| no | tickers, CUSIPs, security names, bank product names | – |
| no | generic roles ("the hiring manager", "Borrower"), reporting periods (Q3, FY2026, H1, tax year 2025), weekday-only or relative dates | – |

Meeting dates vs birth dates: both are gold, at different tiers (date_of_birth direct, meeting/due dates `date`
indirect), matching the existing finance sets. A preset that keeps non-birth dates (owner's "names and addresses
only") can therefore be scored by dropping the indirect `date` gold. Salaries are sensitive but have no label in the
current taxonomy; they are counted as non-gold here and flagged as a candidate for a future label/preset.

### Sets

| Set | Role | Branch | Docs | Seed | Generator |
|---|---|---|---:|---:|---|
| `data/eval/dev_work.jsonl` | dev (tune freely) | claude/research-data | 200 | 20261218 | `data/tools/gen_work.py` |
| `data/eval/dev_finance_v2.jsonl` | dev (tune freely) | claude/research-data | 200 | 20261219 | `data/tools/gen_finance.py` |
| `data/eval/heldout_work.jsonl` | **held-out** | claude/research-heldout only | 200 | 7310442 | `data/tools/heldout/gen_work_ho.py` |
| `data/eval/heldout_finance_v2.jsonl` | **held-out** | claude/research-heldout only | 200 | 5582913 | `data/tools/heldout/gen_finance_ho.py` |

Document types (same type names across dev and held-out so per-type numbers line up; the templates differ):

- **work**: email_thread (40; headers, signatures, quoted / forwarded chains), chat_log (30; Slack / Teams / IRC-style
  or WhatsApp / Teams / Discord-style exports with handles and @mentions), meeting_notes (22; attendee lists, action
  items / Zoom transcripts), hr_record (18; US employee record / UK new-starter form), offer_letter (14; offer letter /
  employment verification letter), comp_table (18; CSV and prose / Markdown and TSV salary tables), perf_review (16;
  annual review / 360 summary), org_chart (12; tree or table / YAML), it_ticket (16; service desk / Jira with logs),
  expense_report (14; card expense report / mileage claim).
- **finance**: bank_statement (16), loan_application (15), kyc_form (15), invoice (15), swift_mt103 (14), iso20022_xml
  (14; pacs.008/pain.001 dev, camt.053 held-out), nacha_ach (12; PPD payroll dev, WEB/CCD with addenda held-out),
  brokerage_statement (14; statement dev, ACATS transfer held-out), trade_confirmation (12; confirm dev, FIX 4.4 drop
  copy held-out), tax_w2 (13), tax_1099 (13; INT/NEC/DIV/MISC dev, B/R held-out), insurance_claim (15; auto/home/health
  claim dev, life beneficiary/death claim held-out), contract (12; MSA/note dev, lease + guaranty held-out),
  csv_export (20; customers/payments/cards dev, chargebacks/wires/AML alerts held-out).

### Counts (from `data/tools/label_stats.py`)

### dev_work.jsonl

200 docs, 161,884 chars (mean 809), 4317 gold spans: 2503 direct, 1814 indirect

| doc_type | docs |
|---|---:|
| chat_log | 30 |
| comp_table | 18 |
| email_thread | 40 |
| expense_report | 14 |
| hr_record | 18 |
| it_ticket | 16 |
| meeting_notes | 22 |
| offer_letter | 14 |
| org_chart | 12 |
| perf_review | 16 |

| tier | label | spans |
|---|---|---:|
| direct | account_number | 16 |
| direct | bank_routing_number | 10 |
| direct | credit_debit_card | 14 |
| direct | date_of_birth | 18 |
| direct | device_identifier | 16 |
| direct | email | 300 |
| direct | employee_id | 104 |
| direct | first_name | 421 |
| direct | ipv4 | 16 |
| direct | last_name | 21 |
| direct | mac_address | 16 |
| direct | name | 1118 |
| direct | password | 16 |
| direct | phone_number | 178 |
| direct | ssn | 18 |
| direct | street_address | 32 |
| direct | user_name | 189 |
| indirect | city | 145 |
| indirect | company | 297 |
| indirect | date | 506 |
| indirect | date_time | 258 |
| indirect | employment_status | 18 |
| indirect | gender | 18 |
| indirect | occupation | 304 |
| indirect | postcode | 32 |
| indirect | state | 32 |
| indirect | time | 204 |

### dev_finance_v2.jsonl

200 docs, 137,776 chars (mean 688), 3824 gold spans: 2136 direct, 1688 indirect

| doc_type | docs |
|---|---:|
| bank_statement | 16 |
| brokerage_statement | 14 |
| contract | 12 |
| csv_export | 20 |
| insurance_claim | 15 |
| invoice | 15 |
| iso20022_xml | 14 |
| kyc_form | 15 |
| loan_application | 15 |
| nacha_ach | 12 |
| swift_mt103 | 14 |
| tax_1099 | 13 |
| tax_w2 | 13 |
| trade_confirmation | 12 |

| tier | label | spans |
|---|---|---:|
| direct | account_number | 192 |
| direct | bank_routing_number | 120 |
| direct | credit_debit_card | 39 |
| direct | customer_id | 94 |
| direct | cvv | 39 |
| direct | date_of_birth | 117 |
| direct | driver_license_number | 13 |
| direct | email | 136 |
| direct | employee_id | 50 |
| direct | first_name | 77 |
| direct | health_plan_beneficiary_number | 5 |
| direct | iban | 89 |
| direct | ipv4 | 54 |
| direct | last_name | 77 |
| direct | license_plate | 4 |
| direct | name | 418 |
| direct | passport_number | 6 |
| direct | phone_number | 149 |
| direct | ssn | 64 |
| direct | street_address | 233 |
| direct | swift_bic | 90 |
| direct | tax_id | 66 |
| direct | vehicle_identifier | 4 |
| indirect | city | 312 |
| indirect | company | 287 |
| indirect | country | 15 |
| indirect | date | 385 |
| indirect | date_time | 29 |
| indirect | occupation | 42 |
| indirect | postcode | 322 |
| indirect | state | 269 |
| indirect | time | 27 |

### heldout_work.jsonl

200 docs, 152,093 chars (mean 760), 4326 gold spans: 2677 direct, 1649 indirect

| doc_type | docs |
|---|---:|
| chat_log | 30 |
| comp_table | 18 |
| email_thread | 40 |
| expense_report | 14 |
| hr_record | 18 |
| it_ticket | 16 |
| meeting_notes | 22 |
| offer_letter | 14 |
| org_chart | 12 |
| perf_review | 16 |

| tier | label | spans |
|---|---|---:|
| direct | account_number | 18 |
| direct | bank_routing_number | 18 |
| direct | date_of_birth | 18 |
| direct | email | 262 |
| direct | employee_id | 118 |
| direct | first_name | 436 |
| direct | ipv4 | 48 |
| direct | ipv6 | 16 |
| direct | last_name | 106 |
| direct | license_plate | 14 |
| direct | name | 1026 |
| direct | national_id | 92 |
| direct | passport_number | 18 |
| direct | phone_number | 164 |
| direct | ssn | 14 |
| direct | street_address | 32 |
| direct | user_name | 277 |
| indirect | age | 18 |
| indirect | city | 279 |
| indirect | company | 179 |
| indirect | date | 338 |
| indirect | date_time | 316 |
| indirect | employment_status | 32 |
| indirect | occupation | 274 |
| indirect | postcode | 32 |
| indirect | race_ethnicity | 18 |
| indirect | state | 14 |
| indirect | time | 149 |

### heldout_finance_v2.jsonl

200 docs, 145,055 chars (mean 725), 4111 gold spans: 2544 direct, 1567 indirect

| doc_type | docs |
|---|---:|
| bank_statement | 16 |
| brokerage_statement | 14 |
| contract | 12 |
| csv_export | 20 |
| insurance_claim | 15 |
| invoice | 15 |
| iso20022_xml | 14 |
| kyc_form | 15 |
| loan_application | 15 |
| nacha_ach | 12 |
| swift_mt103 | 14 |
| tax_1099 | 13 |
| tax_w2 | 13 |
| trade_confirmation | 12 |

| tier | label | spans |
|---|---|---:|
| direct | account_number | 193 |
| direct | bank_routing_number | 92 |
| direct | credit_debit_card | 45 |
| direct | customer_id | 112 |
| direct | date_of_birth | 106 |
| direct | driver_license_number | 15 |
| direct | email | 117 |
| direct | first_name | 80 |
| direct | iban | 125 |
| direct | ipv4 | 112 |
| direct | last_name | 80 |
| direct | license_plate | 12 |
| direct | name | 609 |
| direct | passport_number | 9 |
| direct | phone_number | 86 |
| direct | ssn | 232 |
| direct | street_address | 249 |
| direct | swift_bic | 102 |
| direct | tax_id | 148 |
| direct | user_name | 15 |
| direct | vehicle_identifier | 5 |
| indirect | city | 250 |
| indirect | company | 330 |
| indirect | country | 9 |
| indirect | date | 392 |
| indirect | date_time | 130 |
| indirect | employment_status | 15 |
| indirect | occupation | 30 |
| indirect | postcode | 206 |
| indirect | state | 205 |

## v2 HARD sets (data engineer, 18 Dec 2026, second round)

Made because the v1 template values are too easy for the models (v1 direct recall 99-100%). Same construction
guarantees as v1 (offsets recorded at write time, `validate_eval.py` passes, dev/held-out from separate generator files
with different templates, other half of the value pools, different seeds). Shared hardening helpers:
`data/tools/synth_hard.py`.

| Set | Role | Branch | Docs | Seed | Generator |
|---|---|---|---:|---:|---|
| `dev_work_hard` | dev | claude/research-data | 200 | 20261220 | `data/tools/gen_work_hard.py` |
| `dev_finance_hard` | dev | claude/research-data | 200 | 20261221 | `data/tools/gen_finance_hard.py` |
| `heldout_work_hard` | **held-out** | claude/research-heldout only | 200 | 9047113 | `data/tools/heldout/gen_work_hard_ho.py` |
| `heldout_finance_hard` | **held-out** | claude/research-heldout only | 200 | 3316580 | `data/tools/heldout/gen_finance_hard_ho.py` |

Overlap of gold name / company / street / email values between each dev and held-out hard twin: 0, apart from
2-3 letter initials (unavoidable: "AS", "C.G."). One held-out template had hard-coded a dev-pool company; it was
replaced before any evaluation.

**What is harder, and how it is labelled (additions to the v1 policy above):**

| Phenomenon | Example (synthetic) | Gold |
|---|---|---|
| nickname / short first name | "Cos", "Dar" | first_name |
| initials | "DL", "M.O." (2-letter initials are deliberately ambiguous: "OS", "IT") | name |
| "Last, First" and "F. Last" | "Okafor, Marguerite", "M. Okafor" | name |
| lower-case / upper-case names | "orla frobisher", "DAGNY MOREAU" | name |
| obfuscated email | "jane dot doe at acme dot com", "jdoe[at]acme[dot]com" | email (whole obfuscated string) |
| spaced / extension / international phones | "8 8 7 5 9 3 8 1 1 2", "466-689-7265 x453", "+49 30 37861751" | phone_number |
| personal URLs | LinkedIn, Calendly, personal OneDrive/SharePoint links | url (whole URL) |
| file paths | `C:\Users\<login>\...\Offer_<First>_<Last>_2026.pdf` | login → user_name, `First_Last` → name |
| wrapped identifiers | IBAN / SSN / NI / account / VIN broken by a line break or across two chat messages | one span containing the break (or one span per message part) |
| typos and OCR noise | "Emri", "Softwarc", "O4/20" | the gold value is the noisy string as written; OCR noise is length-preserving, applied after build |
| non-US IDs | Indian PAN, GSTIN, UK UTR, German Steuer-ID, EU VAT → tax_id; Aadhaar (also masked), UK NI, EU ID card → national_id; IFSC, UK sort code → bank_routing_number | as shown |
| non-US addresses | EU street + postcode + city + country; Indian flat/apartment/road lines | street_address / postcode / city / state / country |
| **traps (NOT gold)** | ID-shaped codes ("PN 512-44-0921", "build 645.680.5706", "HS code 4503.79.76", ISINs, PO/order/case numbers), tools and public companies used as products ("Microsoft Teams", "Workday", "Visa", "Apple Pay", "Amazon Web Services"), eponyms ("the Turing room", "Murphy's law", "a Benjamin Franklin quote"), generic roles ("the CFO", "our auditor", "IT"), pronouns in signatures, road intersections in claim notes | – |

Document types (`doc_type` on every row; same names in dev and held-out, different templates):
work: email_thread 35, chat_log 30, meeting_notes 25, hr_record 20, comp_table 20, perf_review 15, it_ticket 20,
expense_report 15, offer_letter 20. Finance: payment_message 30, bank_statement 25, kyc_form 25, loan_application 25,
client_chat 20, invoice 20, swift_mt103 + iso20022_xml 20 (dev split at random, held-out 10 + 10), tax_w2 + tax_1099 15,
insurance_claim 20 (held-out finance: same nine families).

**doc_type backfill.** Every row in every `data/eval/*.jsonl` set now has `doc_type` (`data/tools/add_doc_type.py`):
Gretel finance sets copy the source `document_type` already stored in `domain`; eval_adversarial uses its `template`;
eval_nemotron_fin looks up `document_type` by uid in nvidia/Nemotron-PII (test split) via the HF datasets-server.
Metadata only; ids, text and spans verified byte-identical before/after; no held-out text was read or printed.

### v2 hard counts (from `data/tools/label_stats.py`)

### dev_work_hard.jsonl

200 docs, 141,042 chars (mean 705), 4100 gold spans: 2886 direct, 1214 indirect

| doc_type | docs |
|---|---:|
| chat_log | 30 |
| comp_table | 20 |
| email_thread | 35 |
| expense_report | 15 |
| hr_record | 20 |
| it_ticket | 20 |
| meeting_notes | 25 |
| offer_letter | 20 |
| perf_review | 15 |

| tier | label | spans |
|---|---|---:|
| direct | account_number | 20 |
| direct | bank_routing_number | 20 |
| direct | credit_debit_card | 15 |
| direct | date_of_birth | 20 |
| direct | email | 200 |
| direct | employee_id | 20 |
| direct | first_name | 653 |
| direct | ipv4 | 58 |
| direct | name | 952 |
| direct | national_id | 92 |
| direct | phone_number | 152 |
| direct | ssn | 47 |
| direct | street_address | 83 |
| direct | tax_id | 35 |
| direct | url | 88 |
| direct | user_name | 431 |
| indirect | city | 83 |
| indirect | company | 99 |
| indirect | date | 331 |
| indirect | date_time | 143 |
| indirect | occupation | 114 |
| indirect | postcode | 55 |
| indirect | state | 40 |
| indirect | time | 349 |

### dev_finance_hard.jsonl

200 docs, 111,769 chars (mean 558), 3140 gold spans: 1946 direct, 1194 indirect

| doc_type | docs |
|---|---:|
| bank_statement | 25 |
| client_chat | 20 |
| insurance_claim | 20 |
| invoice | 20 |
| iso20022_xml | 11 |
| kyc_form | 25 |
| loan_application | 25 |
| payment_message | 30 |
| swift_mt103 | 9 |
| tax_1099 | 6 |
| tax_w2 | 9 |

| tier | label | spans |
|---|---|---:|
| direct | account_number | 123 |
| direct | bank_routing_number | 41 |
| direct | customer_id | 20 |
| direct | date_of_birth | 25 |
| direct | email | 106 |
| direct | first_name | 358 |
| direct | iban | 84 |
| direct | last_name | 9 |
| direct | license_plate | 20 |
| direct | name | 655 |
| direct | national_id | 25 |
| direct | phone_number | 153 |
| direct | ssn | 48 |
| direct | street_address | 145 |
| direct | swift_bic | 50 |
| direct | tax_id | 64 |
| direct | vehicle_identifier | 20 |
| indirect | city | 136 |
| indirect | company | 246 |
| indirect | country | 14 |
| indirect | date | 467 |
| indirect | date_time | 131 |
| indirect | occupation | 25 |
| indirect | postcode | 110 |
| indirect | state | 65 |

### heldout_work_hard.jsonl

200 docs, 122,082 chars (mean 610), 3741 gold spans: 2691 direct, 1050 indirect

| doc_type | docs |
|---|---:|
| chat_log | 30 |
| comp_table | 20 |
| email_thread | 35 |
| expense_report | 15 |
| hr_record | 20 |
| it_ticket | 20 |
| meeting_notes | 25 |
| offer_letter | 20 |
| perf_review | 15 |

| tier | label | spans |
|---|---|---:|
| direct | account_number | 20 |
| direct | credit_debit_card | 15 |
| direct | device_identifier | 20 |
| direct | email | 452 |
| direct | employee_id | 20 |
| direct | first_name | 350 |
| direct | iban | 122 |
| direct | ipv4 | 67 |
| direct | name | 1322 |
| direct | phone_number | 113 |
| direct | street_address | 40 |
| direct | swift_bic | 20 |
| direct | tax_id | 40 |
| direct | url | 90 |
| indirect | city | 70 |
| indirect | company | 133 |
| indirect | country | 142 |
| indirect | date | 192 |
| indirect | date_time | 102 |
| indirect | occupation | 80 |
| indirect | postcode | 40 |
| indirect | time | 291 |

### heldout_finance_hard.jsonl

200 docs, 111,865 chars (mean 559), 3626 gold spans: 2330 direct, 1296 indirect

| doc_type | docs |
|---|---:|
| bank_statement | 25 |
| client_chat | 20 |
| insurance_claim | 20 |
| invoice | 20 |
| iso20022_xml | 10 |
| kyc_form | 25 |
| loan_application | 25 |
| payment_message | 30 |
| swift_mt103 | 10 |
| tax_1099 | 11 |
| tax_w2 | 4 |

| tier | label | spans |
|---|---|---:|
| direct | account_number | 89 |
| direct | bank_routing_number | 125 |
| direct | credit_debit_card | 28 |
| direct | customer_id | 55 |
| direct | cvv | 14 |
| direct | date_of_birth | 44 |
| direct | email | 91 |
| direct | first_name | 521 |
| direct | iban | 90 |
| direct | name | 804 |
| direct | national_id | 39 |
| direct | passport_number | 25 |
| direct | phone_number | 100 |
| direct | ssn | 67 |
| direct | street_address | 158 |
| direct | swift_bic | 20 |
| direct | tax_id | 60 |
| indirect | city | 193 |
| indirect | company | 226 |
| indirect | country | 25 |
| indirect | date | 288 |
| indirect | date_time | 10 |
| indirect | occupation | 20 |
| indirect | postcode | 121 |
| indirect | state | 35 |
| indirect | time | 378 |

## Id hygiene (18 Dec 2026)

- Held-out eval_nemotron_fin_structured: 7 duplicate ids renamed `__dupN` with the supervisor's approval, using
  `data/tools/dedupe_ids.py --ids-only` (never compares or prints text); text, spans, other fields and line order verified
  identical by script; the file is byte-identical to the copy on claude/research-data. Dev-set renames are on claude/research-data.

## Structured-payments pack for H4 (data engineer, 18 Dec 2026)

Built for H4 (structure-aware parsing) from the Scout's field dictionary (`research/data/field_dictionary.json`,
`research/briefs/B10-field-dictionary.md`). Templates and seeded random values only; no LLM, no real or scraped data.

| Set | Role | Branch | Docs | Seed | Generator |
|---|---|---|---:|---:|---|
| `dev_payments_struct` | dev | claude/research-data | 200 | 20261222 | `data/tools/gen_payments_struct.py` (+ `synth_struct.py`) |
| `heldout_payments_struct` | **held-out** | claude/research-heldout only | 200 | 4471209 | `data/tools/heldout/gen_payments_struct_ho.py` |

**Formats (doc_type, dev count):** ISO 20022 `iso20022_pain001` (18), `iso20022_pacs008` (16), `iso20022_camt053` (14),
`iso20022_camt054` (10); SWIFT `swift_mt103` (18), `swift_mt940` (14); FIX `fix_execution_report` (10),
`fix_allocation` (8); `nacha_ach` (14); UN/EDIFACT `edifact_invoic` (8), `edifact_paymul` (8) with NAD/CTA/COM/FII;
`tax_w2` (12), `tax_1099` (12); `csv_payroll` (10), `csv_vendor_master` (8), `json_bank_transactions` (10),
`json_hr_record` (10). The held-out twin has the same families (FIX split 8 / 5 / 5 with a held-out-only
`fix_trade_capture`) but different templates: other message versions, a Dutch `/TRTP/` MT940 :86:, FIX 4.2 / FIXT
headers, EDIFACT D.01B, a box-style W-2, a UK/US payroll CSV with other columns, Stripe-style customer JSON, a
workers-API-style HR JSON, other remittance wording; other half of every value pool (people, companies, streets,
cities, banks, EU addresses). Gold-value overlap between the twins: 0 apart from two 1-2 digit ISO `BldgNb` values.

**The `role` key.** Every gold span has `"role": "party"` or `"role": "institution"`, from the field's position (the
nearest-role-ancestor rule in B10), not from whether the holder is a person or a company:

| role | Slots |
|---|---|
| party | Dbtr / Cdtr / UltmtDbtr / UltmtCdtr / InitgPty / account Ownr and their accounts, ids, contacts; camt related parties; MT103 :50a: / :59a:; MT940 :25: account and :86: counterparties; FIX client / trader / customer account / allocation accounts and nested parties; NACHA receiver account, individual id and name, addenda names; EDIFACT NAD/CTA/COM and FII account + holder of trading and payment parties; W-2 employee; 1099 recipient; CSV/JSON employee, customer, vendor and contact columns; transaction dates and message timestamps |
| institution | agent / servicer / intermediary BICFI, clearing member ids (ABA, sort code), agent names and branch addresses; MT header BICs, :52a: :53B: :56a: :57a: :72:/INS/; MT940 :86: counterparty-bank BICs; FIX executing / clearing firm BICs; NACHA immediate destination / origin routing and names, originator company name and Company Identification, RDFI routing; EDIFACT FII bank BIC / routing, name and town; W-2 employer name, address, EIN, state id; 1099 payer name, address, phone, TIN, RTN; CSV/JSON bank name, routing, BIC, branch city, employer name / EIN / address |

**Labels are unchanged from the current taxonomy**, as the supervisor asked: institution identifiers stay gold direct
(`swift_bic`, `bank_routing_number`, `tax_id`, `account_number` for MT 53B nostro accounts, `street_address` and
`phone_number`); bank and employer names are `company` (indirect); dates `date` / `date_time` (indirect), DOB
`date_of_birth` (direct), as in our other packs. This lets the pack be scored two ways: all gold (today's policy)
and party-only gold (if the owner rules institution values not personal; redacting them then counts as a false
positive). `data/tools/run_baseline.py` reports both, plus recall per role, whenever spans carry `role`.

**Never gold (by design, matching the dictionary's never_redact list):** amounts, currencies, counts, control sums,
MsgId / PmtInfId / InstrId / EndToEndId / TxId / UETR / AcctSvcrRef / :20: / ClOrdID / ExecID / trace numbers,
LEIs, GLNs, ISINs, symbols, code-list values (SvcLvl, ChrgBr, BkTxCd, SEC codes, FIX enums, EDIFACT qualifiers),
2-letter country codes, NACHA truncated ODFI prefixes, creditor references (RF...), invoice and PO numbers.
Unchanged edge cases worth knowing: ISO `BldgNb` is its own `street_address` span (often 1-4 digits); NACHA names are
the 22-character truncation as written; MT940 :61: value date (YYMMDD) and entry date (MMDD) are two adjacent `date`
spans; FIX trader ids (50= / 116= / 448= with role 11/12/36) are `user_name`; FIX 523= sub-ids follow 803= (9 name,
8 email, 7 phone); `^A`, `|` or a real SOH (U+0001) separate FIX fields.

Validation: `validate_eval.py` passes on both sets (offsets, labels, tiers, overlaps, no unlabelled repeat of a gold
direct value); every span has a role (asserted in `synth_struct.RDoc.build`). Sizes: dev 4,760 spans (party 2,006
direct + 1,417 indirect; institution 774 direct + 563 indirect); held-out 4,746 spans (party 2,023 direct + 1,359
indirect; institution 776 direct + 588 indirect). This branch also carries `bench/score.py`, `data/tools/run_baseline.py`
and `data/tools/synth_struct.py` from claude/research-data (byte-identical) so the held-out baseline can be re-run here.
