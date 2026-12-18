# Dev baseline (Standard mode, before any change)

Generated 2026-12-18 08:02 UTC by `data/tools/run_baseline.py --mode standard` (shipped `redactd.pipeline.Pipeline`, metrics from `bench/score.py`). Numbers only; no document text. Recall @50/@90 = share of gold entities with ≥50% / ≥90% of their characters redacted. Doc-direct = share of documents with every direct identifier caught (@50). Char / span precision and FPs per 1k chars count predictions outside any gold span. Type accuracy = coarse type of the covering prediction matches the gold label's.

## Summary (raw gold)

| Set | Docs | Direct n | Direct @50 | Direct @90 | Indirect n | Indirect @50 | Indirect @90 | Doc-direct | Char P | Span P | FP / 1k chars | Type acc | Over-redaction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dev_work | 200 | 2503 | 100.0 | 99.9 | 1814 | 99.8 | 98.7 | 99.5 | 81.3 | 70.2 | 11.045 | 97.7 | 1.225 |
| dev_finance_v2 | 200 | 2136 | 98.8 | 98.7 | 1688 | 99.1 | 98.5 | 95.5 | 66.8 | 55.3 | 18.196 | 93.5 | 1.485 |

## Policy-adjusted gold (`bench/gold_policy.py`)

| Set | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Doc-direct | Char P | Span P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dev_work | 100.0 | 99.9 | 99.9 | 98.8 | 99.5 | 81.3 | 70.1 | 11.076 |
| dev_finance_v2 | 98.8 | 98.7 | 99.1 | 98.5 | 95.5 | 66.8 | 55.3 | 18.196 |

## Leak search

| Set | Gold direct values still in output | of | Docs affected | leak_check failures |
|---|---:|---:|---:|---:|
| dev_work | 0 | 1722 | 0 / 200 | 0 |
| dev_finance_v2 | 24 | 2106 | 8 / 200 | 0 |

## dev_work: by document type (raw)

| doc_type | Direct n | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| chat_log | 387 | 100.0 | 99.7 | 100.0 | 100.0 | 83.5 | 11.734 |
| comp_table | 188 | 100.0 | 100.0 | 100.0 | 100.0 | 70.2 | 26.335 |
| email_thread | 851 | 100.0 | 100.0 | 99.8 | 95.3 | 86.4 | 6.636 |
| expense_report | 62 | 100.0 | 100.0 | 100.0 | 100.0 | 81.5 | 8.523 |
| hr_record | 235 | 100.0 | 100.0 | 98.1 | 96.9 | 82.3 | 8.666 |
| it_ticket | 144 | 99.3 | 98.6 | 100.0 | 100.0 | 70.6 | 16.316 |
| meeting_notes | 253 | 100.0 | 100.0 | 100.0 | 100.0 | 83.6 | 11.821 |
| offer_letter | 112 | 100.0 | 100.0 | 100.0 | 100.0 | 79.5 | 7.127 |
| org_chart | 134 | 100.0 | 100.0 | 100.0 | 100.0 | 84.6 | 18.902 |
| perf_review | 137 | 100.0 | 100.0 | 100.0 | 100.0 | 63.3 | 14.67 |

### dev_work: recall by gold label

| tier:label | n | @50 | @90 |
|---|---:|---:|---:|
| direct:account_number | 16 | 100.0 | 100.0 |
| direct:bank_routing_number | 10 | 100.0 | 100.0 |
| direct:credit_debit_card | 14 | 100.0 | 100.0 |
| direct:date_of_birth | 18 | 100.0 | 100.0 |
| direct:device_identifier | 16 | 100.0 | 93.8 |
| direct:email | 300 | 100.0 | 100.0 |
| direct:employee_id | 104 | 100.0 | 100.0 |
| direct:first_name | 421 | 100.0 | 100.0 |
| direct:ipv4 | 16 | 100.0 | 100.0 |
| direct:last_name | 21 | 100.0 | 100.0 |
| direct:mac_address | 16 | 100.0 | 100.0 |
| direct:name | 1118 | 99.9 | 99.9 |
| direct:password | 16 | 100.0 | 93.8 |
| direct:phone_number | 178 | 100.0 | 100.0 |
| direct:ssn | 18 | 100.0 | 100.0 |
| direct:street_address | 32 | 100.0 | 100.0 |
| direct:user_name | 189 | 100.0 | 100.0 |
| indirect:city | 145 | 100.0 | 100.0 |
| indirect:company | 297 | 100.0 | 100.0 |
| indirect:date | 506 | 100.0 | 100.0 |
| indirect:date_time | 258 | 100.0 | 93.0 |
| indirect:employment_status | 18 | 83.3 | 72.2 |
| indirect:gender | 18 | 100.0 | 100.0 |
| indirect:occupation | 304 | 99.7 | 99.7 |
| indirect:postcode | 32 | 100.0 | 100.0 |
| indirect:state | 32 | 100.0 | 100.0 |
| indirect:time | 204 | 100.0 | 100.0 |

## dev_finance_v2: by document type (raw)

| doc_type | Direct n | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| bank_statement | 82 | 98.8 | 98.8 | 95.0 | 93.8 | 53.3 | 24.507 |
| brokerage_statement | 98 | 100.0 | 100.0 | 100.0 | 100.0 | 37.7 | 35.586 |
| contract | 98 | 100.0 | 100.0 | 100.0 | 99.1 | 86.8 | 2.293 |
| csv_export | 614 | 96.6 | 96.6 | 100.0 | 100.0 | 83.7 | 21.708 |
| insurance_claim | 146 | 100.0 | 100.0 | 100.0 | 100.0 | 84.5 | 7.988 |
| invoice | 132 | 100.0 | 100.0 | 100.0 | 100.0 | 83.2 | 13.746 |
| iso20022_xml | 91 | 100.0 | 100.0 | 100.0 | 100.0 | 29.2 | 48.795 |
| kyc_form | 135 | 100.0 | 100.0 | 100.0 | 100.0 | 92.7 | 2.672 |
| loan_application | 159 | 100.0 | 100.0 | 100.0 | 100.0 | 86.5 | 7.209 |
| nacha_ach | 224 | 99.6 | 98.2 | 88.9 | 75.0 | 45.9 | 7.286 |
| swift_mt103 | 140 | 98.6 | 98.6 | 100.0 | 100.0 | 69.6 | 28.337 |
| tax_1099 | 78 | 100.0 | 100.0 | 100.0 | 100.0 | 87.7 | 5.299 |
| tax_w2 | 91 | 100.0 | 100.0 | 100.0 | 100.0 | 57.0 | 18.215 |
| trade_confirmation | 48 | 100.0 | 100.0 | 100.0 | 100.0 | 61.2 | 15.848 |

### dev_finance_v2: recall by gold label

| tier:label | n | @50 | @90 |
|---|---:|---:|---:|
| direct:account_number | 192 | 100.0 | 100.0 |
| direct:bank_routing_number | 120 | 100.0 | 100.0 |
| direct:credit_debit_card | 39 | 100.0 | 100.0 |
| direct:customer_id | 94 | 100.0 | 100.0 |
| direct:cvv | 39 | 46.2 | 46.2 |
| direct:date_of_birth | 117 | 100.0 | 100.0 |
| direct:driver_license_number | 13 | 100.0 | 100.0 |
| direct:email | 136 | 100.0 | 100.0 |
| direct:employee_id | 50 | 100.0 | 94.0 |
| direct:first_name | 77 | 100.0 | 100.0 |
| direct:health_plan_beneficiary_number | 5 | 100.0 | 100.0 |
| direct:iban | 89 | 100.0 | 100.0 |
| direct:ipv4 | 54 | 100.0 | 100.0 |
| direct:last_name | 77 | 100.0 | 100.0 |
| direct:license_plate | 4 | 100.0 | 100.0 |
| direct:name | 418 | 99.5 | 99.5 |
| direct:passport_number | 6 | 100.0 | 100.0 |
| direct:phone_number | 149 | 100.0 | 100.0 |
| direct:ssn | 64 | 100.0 | 100.0 |
| direct:street_address | 233 | 100.0 | 100.0 |
| direct:swift_bic | 90 | 97.8 | 97.8 |
| direct:tax_id | 66 | 100.0 | 100.0 |
| direct:vehicle_identifier | 4 | 100.0 | 100.0 |
| indirect:city | 312 | 97.8 | 97.8 |
| indirect:company | 287 | 96.9 | 94.1 |
| indirect:country | 15 | 100.0 | 100.0 |
| indirect:date | 385 | 100.0 | 100.0 |
| indirect:date_time | 29 | 100.0 | 100.0 |
| indirect:occupation | 42 | 100.0 | 97.6 |
| indirect:postcode | 322 | 100.0 | 100.0 |
| indirect:state | 269 | 100.0 | 100.0 |
| indirect:time | 27 | 100.0 | 100.0 |

## Reading these numbers

- DEV sets: inspect and tune freely. Held-out twins (different templates, disjoint value pools) are on
  `claude/research-heldout`, baselined there in `research/evals/baseline_heldout.md` (evaluator only).
- Template-generated values are easier for the models than real documents: direct recall here is a regression floor,
  not a real-world claim. The sets are most useful for precision (FPs per 1k chars, span precision), structured formats
  (NACHA, ISO 20022 XML, MT103, CSV/TSV exports) and type accuracy, and for the work pack's look-alike non-PII.
- Gold policy: `research/data/DATASHEET.md`. Salaries, ticket/invoice/claim references, product and team names,
  tickers/CUSIPs and reporting periods are NOT gold, so redacting them counts as a false positive.
- Code at commit 78791e9 (program branch); models from `scripts/fetch_models.sh`. Per-miss detail for dev:
  `python bench/report.py --mode standard --sets dev_work --miss` after adding the set name to `bench/report.py` SETS,
  or score directly with `data/tools/run_baseline.py`.
