# Held-out baseline (Standard mode, before any change)

Generated 2026-12-18 08:13 UTC by `data/tools/run_baseline.py --mode standard` (shipped `redactd.pipeline.Pipeline`, metrics from `bench/score.py`). Numbers only; no document text. Recall @50/@90 = share of gold entities with ≥50% / ≥90% of their characters redacted. Doc-direct = share of documents with every direct identifier caught (@50). Char / span precision and FPs per 1k chars count predictions outside any gold span. Type accuracy = coarse type of the covering prediction matches the gold label's.

## Summary (raw gold)

| Set | Docs | Direct n | Direct @50 | Direct @90 | Indirect n | Indirect @50 | Indirect @90 | Doc-direct | Char P | Span P | FP / 1k chars | Type acc | Over-redaction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| heldout_work_hard | 200 | 2691 | 98.6 | 95.4 | 1050 | 99.7 | 99.5 | 81.0 | 84.9 | 75.4 | 9.723 | 86.2 | 1.161 |
| heldout_finance_hard | 200 | 2330 | 98.3 | 95.2 | 1296 | 98.8 | 96.3 | 87.0 | 68.1 | 59.1 | 21.195 | 88.3 | 1.426 |
| heldout_work | 200 | 2677 | 100.0 | 100.0 | 1649 | 98.1 | 97.0 | 100.0 | 80.0 | 73.0 | 10.217 | 95.2 | 1.234 |
| heldout_finance_v2 | 200 | 2544 | 99.9 | 99.4 | 1567 | 98.9 | 96.9 | 99.0 | 64.8 | 51.2 | 23.757 | 84.7 | 1.53 |

## All-mentions entity recall (raw gold)

Mentions grouped by exact string within a document (TAB-style lower bound; no co-reference across surface forms). An entity counts only if every mention is ≥50% masked.

| Set | Direct entities | Direct mentions | Direct all-mentions recall | Indirect entities | Indirect all-mentions recall |
|---|---:|---:|---:|---:|---:|
| heldout_work_hard | 2325 | 2691 | 98.3 | 996 | 99.7 |
| heldout_finance_hard | 2058 | 2330 | 98.6 | 1201 | 98.7 |
| heldout_work | 1992 | 2677 | 100.0 | 1558 | 98.3 |
| heldout_finance_v2 | 2429 | 2544 | 99.9 | 1461 | 99.2 |

## Policy-adjusted gold (`bench/gold_policy.py`)

| Set | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Doc-direct | Char P | Span P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| heldout_work_hard | 98.6 | 95.4 | 99.7 | 99.5 | 81.5 | 84.9 | 75.4 | 9.723 |
| heldout_finance_hard | 98.4 | 95.2 | 98.8 | 96.3 | 87.5 | 68.1 | 59.1 | 21.195 |
| heldout_work | 100.0 | 100.0 | 98.1 | 97.0 | 100.0 | 80.0 | 73.0 | 10.217 |
| heldout_finance_v2 | 99.9 | 99.4 | 98.9 | 96.9 | 99.0 | 64.8 | 51.2 | 23.757 |

## Leak search

| Set | Gold direct values still in output | of | Docs affected | leak_check failures |
|---|---:|---:|---:|---:|
| heldout_work_hard | 41 | 2325 | 37 / 200 | 0 |
| heldout_finance_hard | 21 | 2058 | 19 / 200 | 0 |
| heldout_work | 0 | 1992 | 0 / 200 | 0 |
| heldout_finance_v2 | 1 | 2429 | 1 / 200 | 0 |

## heldout_work_hard: by document type (raw)

| doc_type | Direct n | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| chat_log | 471 | 100.0 | 91.7 | 100.0 | 100.0 | 91.5 | 8.148 |
| comp_table | 401 | 98.2 | 98.0 | 100.0 | 100.0 | 93.1 | 6.228 |
| email_thread | 609 | 98.9 | 95.1 | 100.0 | 100.0 | 90.0 | 6.541 |
| expense_report | 60 | 78.3 | 76.7 | 100.0 | 100.0 | 69.0 | 15.077 |
| hr_record | 180 | 100.0 | 99.4 | 100.0 | 100.0 | 75.1 | 9.519 |
| it_ticket | 281 | 99.3 | 98.2 | 100.0 | 100.0 | 77.5 | 10.356 |
| meeting_notes | 395 | 97.7 | 94.4 | 99.2 | 99.2 | 71.0 | 16.755 |
| offer_letter | 200 | 100.0 | 98.5 | 98.6 | 98.6 | 89.5 | 5.319 |
| perf_review | 94 | 98.9 | 97.9 | 100.0 | 94.1 | 52.7 | 25.287 |

### heldout_work_hard: recall by gold label

| tier:label | n | @50 | @90 |
|---|---:|---:|---:|
| direct:account_number | 20 | 100.0 | 100.0 |
| direct:credit_debit_card | 15 | 13.3 | 6.7 |
| direct:device_identifier | 20 | 100.0 | 100.0 |
| direct:email | 452 | 100.0 | 91.4 |
| direct:employee_id | 20 | 100.0 | 100.0 |
| direct:first_name | 350 | 97.7 | 97.7 |
| direct:iban | 122 | 100.0 | 100.0 |
| direct:ipv4 | 67 | 100.0 | 100.0 |
| direct:name | 1322 | 99.2 | 96.1 |
| direct:phone_number | 113 | 93.8 | 93.8 |
| direct:street_address | 40 | 100.0 | 100.0 |
| direct:swift_bic | 20 | 100.0 | 100.0 |
| direct:tax_id | 40 | 100.0 | 100.0 |
| direct:url | 90 | 100.0 | 95.6 |
| indirect:city | 70 | 100.0 | 100.0 |
| indirect:company | 133 | 97.7 | 96.2 |
| indirect:country | 142 | 100.0 | 100.0 |
| indirect:date | 192 | 100.0 | 100.0 |
| indirect:date_time | 102 | 100.0 | 100.0 |
| indirect:occupation | 80 | 100.0 | 100.0 |
| indirect:postcode | 40 | 100.0 | 100.0 |
| indirect:time | 291 | 100.0 | 100.0 |

## heldout_finance_hard: by document type (raw)

| doc_type | Direct n | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| bank_statement | 294 | 99.3 | 99.3 | 96.0 | 87.7 | 72.4 | 20.223 |
| client_chat | 224 | 100.0 | 100.0 | 100.0 | 100.0 | 83.0 | 5.827 |
| insurance_claim | 180 | 99.4 | 88.9 | 100.0 | 99.3 | 76.0 | 17.29 |
| invoice | 160 | 99.4 | 98.8 | 98.3 | 98.3 | 79.6 | 15.597 |
| iso20022_xml | 140 | 100.0 | 100.0 | 100.0 | 100.0 | 25.4 | 61.905 |
| kyc_form | 275 | 98.6 | 90.9 | 100.0 | 100.0 | 77.3 | 13.09 |
| loan_application | 348 | 91.7 | 83.9 | 100.0 | 100.0 | 77.7 | 14.634 |
| payment_message | 544 | 99.6 | 98.5 | 100.0 | 100.0 | 82.4 | 12.66 |
| swift_mt103 | 90 | 100.0 | 100.0 | 100.0 | 100.0 | 82.7 | 14.034 |
| tax_1099 | 55 | 100.0 | 100.0 | 100.0 | 100.0 | 64.3 | 23.404 |
| tax_w2 | 20 | 100.0 | 100.0 | 100.0 | 100.0 | 75.8 | 10.717 |

### heldout_finance_hard: recall by gold label

| tier:label | n | @50 | @90 |
|---|---:|---:|---:|
| direct:account_number | 89 | 100.0 | 100.0 |
| direct:bank_routing_number | 125 | 100.0 | 100.0 |
| direct:credit_debit_card | 28 | 100.0 | 100.0 |
| direct:customer_id | 55 | 100.0 | 100.0 |
| direct:cvv | 14 | 100.0 | 100.0 |
| direct:date_of_birth | 44 | 100.0 | 100.0 |
| direct:email | 91 | 100.0 | 38.5 |
| direct:first_name | 521 | 99.6 | 99.6 |
| direct:iban | 90 | 100.0 | 100.0 |
| direct:name | 804 | 99.0 | 97.5 |
| direct:national_id | 39 | 100.0 | 92.3 |
| direct:passport_number | 25 | 100.0 | 100.0 |
| direct:phone_number | 100 | 96.0 | 94.0 |
| direct:ssn | 67 | 62.7 | 61.2 |
| direct:street_address | 158 | 100.0 | 100.0 |
| direct:swift_bic | 20 | 100.0 | 100.0 |
| direct:tax_id | 60 | 100.0 | 100.0 |
| indirect:city | 193 | 99.0 | 99.0 |
| indirect:company | 226 | 94.2 | 92.0 |
| indirect:country | 25 | 100.0 | 100.0 |
| indirect:date | 288 | 99.7 | 90.3 |
| indirect:date_time | 10 | 100.0 | 100.0 |
| indirect:occupation | 20 | 100.0 | 100.0 |
| indirect:postcode | 121 | 100.0 | 100.0 |
| indirect:state | 35 | 100.0 | 100.0 |
| indirect:time | 378 | 100.0 | 100.0 |

## heldout_work: by document type (raw)

| doc_type | Direct n | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| chat_log | 512 | 100.0 | 100.0 | 99.8 | 99.8 | 88.3 | 10.185 |
| comp_table | 344 | 100.0 | 100.0 | 98.7 | 98.0 | 72.5 | 10.716 |
| email_thread | 479 | 100.0 | 100.0 | 100.0 | 91.8 | 87.2 | 7.57 |
| expense_report | 98 | 100.0 | 100.0 | 100.0 | 100.0 | 91.2 | 3.19 |
| hr_record | 270 | 100.0 | 100.0 | 89.5 | 89.5 | 69.2 | 14.545 |
| it_ticket | 224 | 100.0 | 100.0 | 100.0 | 100.0 | 78.7 | 9.136 |
| meeting_notes | 372 | 100.0 | 100.0 | 100.0 | 100.0 | 72.6 | 12.933 |
| offer_letter | 98 | 100.0 | 100.0 | 100.0 | 100.0 | 84.6 | 4.459 |
| org_chart | 168 | 100.0 | 100.0 | 93.5 | 93.5 | 83.5 | 12.654 |
| perf_review | 112 | 100.0 | 100.0 | 100.0 | 100.0 | 58.6 | 15.278 |

### heldout_work: recall by gold label

| tier:label | n | @50 | @90 |
|---|---:|---:|---:|
| direct:account_number | 18 | 100.0 | 100.0 |
| direct:bank_routing_number | 18 | 100.0 | 100.0 |
| direct:date_of_birth | 18 | 100.0 | 100.0 |
| direct:email | 262 | 100.0 | 100.0 |
| direct:employee_id | 118 | 100.0 | 100.0 |
| direct:first_name | 436 | 100.0 | 100.0 |
| direct:ipv4 | 48 | 100.0 | 100.0 |
| direct:ipv6 | 16 | 100.0 | 100.0 |
| direct:last_name | 106 | 100.0 | 100.0 |
| direct:license_plate | 14 | 100.0 | 100.0 |
| direct:name | 1026 | 100.0 | 100.0 |
| direct:national_id | 92 | 100.0 | 100.0 |
| direct:passport_number | 18 | 100.0 | 100.0 |
| direct:phone_number | 164 | 100.0 | 100.0 |
| direct:ssn | 14 | 100.0 | 100.0 |
| direct:street_address | 32 | 100.0 | 100.0 |
| direct:user_name | 277 | 100.0 | 100.0 |
| indirect:age | 18 | 100.0 | 100.0 |
| indirect:city | 279 | 100.0 | 100.0 |
| indirect:company | 179 | 98.9 | 98.9 |
| indirect:date | 338 | 100.0 | 100.0 |
| indirect:date_time | 316 | 100.0 | 94.6 |
| indirect:employment_status | 32 | 50.0 | 50.0 |
| indirect:occupation | 274 | 95.6 | 95.3 |
| indirect:postcode | 32 | 100.0 | 100.0 |
| indirect:race_ethnicity | 18 | 94.4 | 94.4 |
| indirect:state | 14 | 100.0 | 100.0 |
| indirect:time | 149 | 100.0 | 100.0 |

## heldout_finance_v2: by document type (raw)

| doc_type | Direct n | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| bank_statement | 155 | 99.4 | 98.7 | 94.4 | 87.5 | 70.5 | 20.23 |
| brokerage_statement | 105 | 100.0 | 100.0 | 100.0 | 100.0 | 78.6 | 7.472 |
| contract | 120 | 100.0 | 100.0 | 100.0 | 100.0 | 83.0 | 6.256 |
| csv_export | 540 | 100.0 | 99.1 | 100.0 | 100.0 | 71.0 | 28.788 |
| insurance_claim | 180 | 100.0 | 100.0 | 97.1 | 95.2 | 90.6 | 4.95 |
| invoice | 135 | 100.0 | 100.0 | 98.3 | 98.3 | 79.7 | 9.863 |
| iso20022_xml | 115 | 100.0 | 100.0 | 100.0 | 100.0 | 27.1 | 50.907 |
| kyc_form | 191 | 100.0 | 100.0 | 100.0 | 100.0 | 82.9 | 10.081 |
| loan_application | 184 | 100.0 | 99.5 | 100.0 | 100.0 | 78.5 | 11.128 |
| nacha_ach | 194 | 99.5 | 97.9 | 100.0 | 63.9 | 48.0 | 12.318 |
| swift_mt103 | 140 | 100.0 | 100.0 | 100.0 | 100.0 | 65.8 | 38.145 |
| tax_1099 | 65 | 100.0 | 100.0 | 100.0 | 100.0 | 66.0 | 28.112 |
| tax_w2 | 338 | 100.0 | 98.8 | 100.0 | 100.0 | 64.7 | 42.914 |
| trade_confirmation | 82 | 100.0 | 100.0 | 100.0 | 100.0 | 50.9 | 39.926 |

### heldout_finance_v2: recall by gold label

| tier:label | n | @50 | @90 |
|---|---:|---:|---:|
| direct:account_number | 193 | 100.0 | 100.0 |
| direct:bank_routing_number | 92 | 100.0 | 100.0 |
| direct:credit_debit_card | 45 | 100.0 | 100.0 |
| direct:customer_id | 112 | 100.0 | 97.3 |
| direct:date_of_birth | 106 | 100.0 | 100.0 |
| direct:driver_license_number | 15 | 100.0 | 93.3 |
| direct:email | 117 | 100.0 | 100.0 |
| direct:first_name | 80 | 100.0 | 100.0 |
| direct:iban | 125 | 100.0 | 100.0 |
| direct:ipv4 | 112 | 100.0 | 100.0 |
| direct:last_name | 80 | 100.0 | 100.0 |
| direct:license_plate | 12 | 100.0 | 100.0 |
| direct:name | 609 | 99.7 | 98.7 |
| direct:passport_number | 9 | 100.0 | 100.0 |
| direct:phone_number | 86 | 100.0 | 100.0 |
| direct:ssn | 232 | 100.0 | 100.0 |
| direct:street_address | 249 | 100.0 | 98.4 |
| direct:swift_bic | 102 | 100.0 | 100.0 |
| direct:tax_id | 148 | 100.0 | 100.0 |
| direct:user_name | 15 | 100.0 | 100.0 |
| direct:vehicle_identifier | 5 | 100.0 | 100.0 |
| indirect:city | 250 | 97.6 | 97.6 |
| indirect:company | 330 | 96.7 | 88.5 |
| indirect:country | 9 | 100.0 | 100.0 |
| indirect:date | 392 | 100.0 | 99.0 |
| indirect:date_time | 130 | 100.0 | 100.0 |
| indirect:employment_status | 15 | 100.0 | 100.0 |
| indirect:occupation | 30 | 100.0 | 100.0 |
| indirect:postcode | 206 | 100.0 | 100.0 |
| indirect:state | 205 | 100.0 | 100.0 |

## Reading these numbers

- These sets live only on `claude/research-heldout`. One held-out check per candidate, by the evaluator; never tune on them.
- `*_hard` sets (v2) target what real colleagues' documents contain: people under several surface forms (nicknames,
  initials, "Last, First"), obfuscated emails, spaced / international phones, identifiers wrapped across lines or chat
  messages, personal URLs and file paths, OCR noise, non-US IDs and addresses, and look-alike traps that are NOT gold.
  The v1 sets (`heldout_work`, `heldout_finance_v2`) are template-easy: read their direct recall as a regression floor.
- All-mentions recall groups gold mentions by exact string within a document (no cross-form co-reference), so it is
  a lower bound on how strict a TAB-style entity metric would be.
- Gold policy: `research/data/DATASHEET.md`. Baseline code = program branch at 41218a8; models from
  `scripts/fetch_models.sh`. This container's int8 maths may differ slightly from CI.

## Structured-payments pack (H4)

Per-role numbers (party / institution, scored with all gold and with party-only gold) for `heldout_payments_struct`
are in `research/evals/baseline_heldout_payments_struct.md`. Run once, before any change; never tune on it.
