# Dev baseline: structured-payments pack (Standard mode, before any change)

Generated 2026-12-18 17:16 UTC by `data/tools/run_baseline.py --mode standard` (shipped `redactd.pipeline.Pipeline`, metrics from `bench/score.py`). Numbers only; no document text. Recall @50/@90 = share of gold entities with ≥50% / ≥90% of their characters redacted. Doc-direct = share of documents with every direct identifier caught (@50). Char / span precision and FPs per 1k chars count predictions outside any gold span. Type accuracy = coarse type of the covering prediction matches the gold label's.

## Summary (raw gold)

| Set | Docs | Direct n | Direct @50 | Direct @90 | Indirect n | Indirect @50 | Indirect @90 | Doc-direct | Char P | Span P | FP / 1k chars | Type acc | Over-redaction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| dev_payments_struct | 200 | 2780 | 99.6 | 99.1 | 1980 | 97.2 | 95.9 | 94.5 | 43.1 | 30.8 | 32.562 | 79.7 | 2.281 |

## All-mentions entity recall (raw gold)

Mentions grouped by exact string within a document (TAB-style lower bound; no co-reference across surface forms). An entity counts only if every mention is ≥50% masked.

| Set | Direct entities | Direct mentions | Direct all-mentions recall | Indirect entities | Indirect all-mentions recall |
|---|---:|---:|---:|---:|---:|
| dev_payments_struct | 2730 | 2780 | 99.6 | 1708 | 97.1 |

## Policy-adjusted gold (`bench/gold_policy.py`)

| Set | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Doc-direct | Char P | Span P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dev_payments_struct | 99.6 | 99.1 | 97.2 | 95.9 | 94.5 | 43.1 | 30.8 | 32.562 |

## Leak search

| Set | Gold direct values still in output | of | Docs affected | leak_check failures |
|---|---:|---:|---:|---:|
| dev_payments_struct | 14 | 2730 | 14 / 200 | 0 |

## By role (structured-payments packs)

Every gold span has role `party` (customer / counterparty slot) or `institution` (bank, agent, clearing, employer / payer slot). Recall per role is computed on that role's gold only.

| Set | Role | Direct n | Direct @50 | Direct @90 | Direct all-mentions | Indirect n | Indirect @50 | Indirect @90 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| dev_payments_struct | party | 2006 | 99.4 | 98.9 | 99.4 | 1417 | 97.5 | 96.8 |
| dev_payments_struct | institution | 774 | 100.0 | 99.9 | 100.0 | 563 | 96.3 | 93.8 |

### Scored both ways

*All gold* = today's taxonomy (institution identifiers are gold direct). *Party-only gold* = as if the owner rules institution values not personal: they leave the gold, and redacting them counts against precision.

| Set | Gold | Direct @50 | Direct @90 | Doc-direct | Char P | Span P | FP / 1k chars | Institution spans redacted (direct) | (indirect) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dev_payments_struct | all | 99.6 | 99.1 | 94.5 | 43.1 | 30.8 | 32.562 | – | – |
| dev_payments_struct | party-only | 99.4 | 98.9 | 94.5 | 31.7 | 23.1 | 36.193 | 774 / 774 | 542 / 563 |

## dev_payments_struct: by document type (raw)

| doc_type | Direct n | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| csv_payroll | 488 | 100.0 | 100.0 | 100.0 | 100.0 | 81.1 | 18.213 |
| csv_vendor_master | 175 | 100.0 | 100.0 | 100.0 | 100.0 | 84.2 | 17.23 |
| edifact_invoic | 59 | 96.6 | 91.5 | 88.5 | 85.1 | 51.6 | 44.091 |
| edifact_paymul | 111 | 100.0 | 95.5 | 89.1 | 84.5 | 66.1 | 40.472 |
| fix_allocation | 58 | 98.3 | 94.8 | 100.0 | 91.7 | 44.1 | 45.782 |
| fix_execution_report | 88 | 97.7 | 97.7 | 100.0 | 100.0 | 52.5 | 41.239 |
| iso20022_camt053 | 153 | 100.0 | 100.0 | 100.0 | 100.0 | 24.2 | 34.92 |
| iso20022_camt054 | 90 | 100.0 | 100.0 | 98.9 | 98.9 | 25.0 | 33.587 |
| iso20022_pacs008 | 197 | 100.0 | 100.0 | 100.0 | 100.0 | 25.7 | 37.635 |
| iso20022_pain001 | 322 | 100.0 | 100.0 | 98.4 | 98.4 | 26.2 | 38.5 |
| json_bank_transactions | 83 | 100.0 | 100.0 | 100.0 | 100.0 | 57.7 | 14.751 |
| json_hr_record | 122 | 100.0 | 100.0 | 100.0 | 100.0 | 88.8 | 5.741 |
| nacha_ach | 265 | 99.6 | 99.6 | 71.4 | 58.2 | 44.5 | 15.037 |
| swift_mt103 | 222 | 100.0 | 99.6 | 100.0 | 100.0 | 61.9 | 36.672 |
| swift_mt940 | 181 | 96.7 | 96.7 | 99.4 | 98.1 | 42.8 | 49.497 |
| tax_1099 | 87 | 100.0 | 100.0 | 100.0 | 100.0 | 67.6 | 11.834 |
| tax_w2 | 79 | 100.0 | 98.7 | 100.0 | 100.0 | 56.9 | 25.276 |

### dev_payments_struct: recall by gold label

| tier:label | n | @50 | @90 |
|---|---:|---:|---:|
| institution:direct:account_number | 10 | 100.0 | 100.0 |
| institution:direct:bank_routing_number | 241 | 100.0 | 100.0 |
| institution:direct:phone_number | 12 | 100.0 | 100.0 |
| institution:direct:street_address | 88 | 100.0 | 100.0 |
| institution:direct:swift_bic | 363 | 100.0 | 99.7 |
| institution:direct:tax_id | 60 | 100.0 | 100.0 |
| institution:indirect:city | 146 | 97.3 | 97.3 |
| institution:indirect:company | 301 | 94.3 | 89.7 |
| institution:indirect:postcode | 65 | 100.0 | 100.0 |
| institution:indirect:state | 51 | 100.0 | 100.0 |
| party:direct:account_number | 307 | 100.0 | 99.4 |
| party:direct:customer_id | 9 | 100.0 | 100.0 |
| party:direct:date_of_birth | 84 | 100.0 | 100.0 |
| party:direct:email | 142 | 100.0 | 100.0 |
| party:direct:employee_id | 106 | 100.0 | 100.0 |
| party:direct:first_name | 83 | 100.0 | 100.0 |
| party:direct:iban | 240 | 100.0 | 100.0 |
| party:direct:last_name | 78 | 100.0 | 100.0 |
| party:direct:name | 461 | 98.0 | 97.8 |
| party:direct:national_id | 10 | 100.0 | 100.0 |
| party:direct:passport_number | 2 | 100.0 | 100.0 |
| party:direct:phone_number | 73 | 100.0 | 100.0 |
| party:direct:ssn | 99 | 100.0 | 100.0 |
| party:direct:street_address | 283 | 100.0 | 97.2 |
| party:direct:user_name | 29 | 89.7 | 89.7 |
| party:indirect:city | 230 | 94.8 | 94.8 |
| party:indirect:company | 211 | 92.4 | 89.6 |
| party:indirect:date | 521 | 100.0 | 100.0 |
| party:indirect:date_time | 122 | 100.0 | 98.4 |
| party:indirect:occupation | 71 | 100.0 | 100.0 |
| party:indirect:postcode | 198 | 99.5 | 98.0 |
| party:indirect:state | 64 | 90.6 | 90.6 |

## Reading these numbers

- Recall is already near ceiling on both roles: the shipped rules and models catch almost every party value and every institution identifier. Remaining direct misses are mostly party names inside FIX / EDIFACT / MT940 `:86:` fields, FIX trader ids (`user_name`) and a few street addresses at @90.
- Precision is the problem H4 targets: char precision is about 43% with all gold and about 32% with party-only gold. All institution direct values (BICs, routing numbers, employer / payer EINs, branch addresses, nostro accounts) are redacted today, so under party-only gold every one of them becomes a false positive; most remaining FPs are references and codes the dictionary lists as never-redact (MsgId, UETR, LEIs, ISINs, trace numbers, amounts).
- "Institution spans redacted" counts institution gold spans with at least 50% of their characters masked: what a role-scoped parser could stop redacting if the owner rules them non-personal. Until then they stay gold direct (recall first).
- Party / institution is positional (see research/data/DATASHEET.md, "Structured-payments pack for H4"); company names of parties are `company` (indirect) in both roles.
