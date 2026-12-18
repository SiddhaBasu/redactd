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

