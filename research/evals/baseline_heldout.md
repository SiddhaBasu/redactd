# Held-out baseline (Standard mode, before any change)

Generated 2026-12-18 08:01 UTC by `data/tools/run_baseline.py --mode standard` (shipped `redactd.pipeline.Pipeline`, metrics from `bench/score.py`). Numbers only; no document text. Recall @50/@90 = share of gold entities with ≥50% / ≥90% of their characters redacted. Doc-direct = share of documents with every direct identifier caught (@50). Char / span precision and FPs per 1k chars count predictions outside any gold span. Type accuracy = coarse type of the covering prediction matches the gold label's.

## Summary (raw gold)

| Set | Docs | Direct n | Direct @50 | Direct @90 | Indirect n | Indirect @50 | Indirect @90 | Doc-direct | Char P | Span P | FP / 1k chars | Type acc | Over-redaction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| heldout_work | 200 | 2677 | 100.0 | 100.0 | 1649 | 98.1 | 97.0 | 100.0 | 80.0 | 73.0 | 10.217 | 95.2 | 1.234 |
| heldout_finance_v2 | 200 | 2544 | 99.9 | 99.4 | 1567 | 98.9 | 96.9 | 99.0 | 64.8 | 51.2 | 23.757 | 84.7 | 1.53 |

## Policy-adjusted gold (`bench/gold_policy.py`)

| Set | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Doc-direct | Char P | Span P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| heldout_work | 100.0 | 100.0 | 98.1 | 97.0 | 100.0 | 80.0 | 73.0 | 10.217 |
| heldout_finance_v2 | 99.9 | 99.4 | 98.9 | 96.9 | 99.0 | 64.8 | 51.2 | 23.757 |

## Leak search

| Set | Gold direct values still in output | of | Docs affected | leak_check failures |
|---|---:|---:|---:|---:|
| heldout_work | 0 | 1992 | 0 / 200 | 0 |
| heldout_finance_v2 | 1 | 2429 | 1 / 200 | 0 |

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
- Template-generated values are easier for the models than real documents: direct recall here is a regression floor, not
  a claim about real-world recall. The sets are most informative for precision (FPs per 1k chars, span precision), for
  the structured formats (NACHA, ISO 20022 XML, MT103, W-2 extracts, CSV exports), and for type accuracy.
- Gold policy is in `research/data/DATASHEET.md`: salaries, ticket/invoice/claim references, product and team names,
  tickers/CUSIPs and reporting periods are deliberately NOT gold, so redacting them counts as a false positive.
- Baseline run on the program-branch code at commit 78791e9 (`research/` shared memory commit); models from
  `scripts/fetch_models.sh` (redactd-small int8, gliner int8). This container's int8 maths may differ slightly from CI.
