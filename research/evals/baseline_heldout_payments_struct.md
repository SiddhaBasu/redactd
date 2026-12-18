# Held-out baseline: structured-payments pack (Standard mode, before any change)

Generated 2026-12-18 17:17 UTC by `data/tools/run_baseline.py --mode standard` (shipped `redactd.pipeline.Pipeline`, metrics from `bench/score.py`). Numbers only; no document text. Recall @50/@90 = share of gold entities with ≥50% / ≥90% of their characters redacted. Doc-direct = share of documents with every direct identifier caught (@50). Char / span precision and FPs per 1k chars count predictions outside any gold span. Type accuracy = coarse type of the covering prediction matches the gold label's.

## Summary (raw gold)

| Set | Docs | Direct n | Direct @50 | Direct @90 | Indirect n | Indirect @50 | Indirect @90 | Doc-direct | Char P | Span P | FP / 1k chars | Type acc | Over-redaction |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| heldout_payments_struct | 200 | 2799 | 99.6 | 99.0 | 1947 | 97.8 | 95.7 | 96.0 | 44.2 | 31.6 | 32.367 | 78.6 | 2.229 |

## All-mentions entity recall (raw gold)

Mentions grouped by exact string within a document (TAB-style lower bound; no co-reference across surface forms). An entity counts only if every mention is ≥50% masked.

| Set | Direct entities | Direct mentions | Direct all-mentions recall | Indirect entities | Indirect all-mentions recall |
|---|---:|---:|---:|---:|---:|
| heldout_payments_struct | 2735 | 2799 | 99.6 | 1643 | 97.6 |

## Policy-adjusted gold (`bench/gold_policy.py`)

| Set | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Doc-direct | Char P | Span P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| heldout_payments_struct | 99.6 | 99.0 | 97.8 | 95.7 | 96.0 | 44.2 | 31.6 | 32.367 |

## Leak search

| Set | Gold direct values still in output | of | Docs affected | leak_check failures |
|---|---:|---:|---:|---:|
| heldout_payments_struct | 14 | 2735 | 12 / 200 | 0 |

## By role (structured-payments packs)

Every gold span has role `party` (customer / counterparty slot) or `institution` (bank, agent, clearing, employer / payer slot). Recall per role is computed on that role's gold only.

| Set | Role | Direct n | Direct @50 | Direct @90 | Direct all-mentions | Indirect n | Indirect @50 | Indirect @90 |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| heldout_payments_struct | party | 2023 | 99.5 | 98.7 | 99.5 | 1359 | 98.0 | 95.7 |
| heldout_payments_struct | institution | 776 | 100.0 | 99.7 | 100.0 | 588 | 97.5 | 95.9 |

### Scored both ways

*All gold* = today's taxonomy (institution identifiers are gold direct). *Party-only gold* = as if the owner rules institution values not personal: they leave the gold, and redacting them counts against precision.

| Set | Gold | Direct @50 | Direct @90 | Doc-direct | Char P | Span P | FP / 1k chars | Institution spans redacted (direct) | (indirect) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| heldout_payments_struct | all | 99.6 | 99.0 | 96.0 | 44.2 | 31.6 | 32.367 | – | – |
| heldout_payments_struct | party-only | 99.5 | 98.7 | 96.0 | 32.4 | 23.1 | 36.356 | 776 / 776 | 573 / 588 |

## heldout_payments_struct: by document type (raw)

| doc_type | Direct n | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| csv_payroll | 504 | 100.0 | 99.8 | 99.5 | 99.5 | 87.1 | 13.206 |
| csv_vendor_master | 240 | 100.0 | 100.0 | 100.0 | 100.0 | 86.8 | 15.454 |
| edifact_invoic | 55 | 100.0 | 90.9 | 88.3 | 80.8 | 52.7 | 45.221 |
| edifact_paymul | 97 | 100.0 | 96.9 | 94.0 | 87.2 | 66.2 | 36.96 |
| fix_allocation | 43 | 100.0 | 97.7 | 100.0 | 100.0 | 64.4 | 27.265 |
| fix_execution_report | 81 | 95.1 | 95.1 | 100.0 | 82.1 | 49.4 | 41.713 |
| fix_trade_capture | 32 | 96.9 | 96.9 | 100.0 | 100.0 | 47.6 | 43.373 |
| iso20022_camt053 | 150 | 100.0 | 99.3 | 99.1 | 98.6 | 23.4 | 35.797 |
| iso20022_camt054 | 96 | 100.0 | 99.0 | 98.9 | 98.9 | 27.4 | 33.819 |
| iso20022_pacs008 | 189 | 100.0 | 100.0 | 98.9 | 98.9 | 26.5 | 37.816 |
| iso20022_pain001 | 323 | 100.0 | 100.0 | 100.0 | 100.0 | 28.8 | 37.646 |
| json_bank_transactions | 91 | 100.0 | 98.9 | 90.9 | 90.9 | 54.4 | 15.727 |
| json_hr_record | 120 | 100.0 | 100.0 | 95.6 | 95.6 | 70.1 | 8.521 |
| nacha_ach | 233 | 98.3 | 97.0 | 93.0 | 76.1 | 45.5 | 13.211 |
| swift_mt103 | 219 | 100.0 | 99.1 | 98.0 | 98.0 | 61.7 | 35.944 |
| swift_mt940 | 166 | 99.4 | 99.4 | 100.0 | 98.1 | 43.1 | 51.105 |
| tax_1099 | 88 | 100.0 | 100.0 | 100.0 | 100.0 | 69.7 | 11.728 |
| tax_w2 | 72 | 100.0 | 100.0 | 98.8 | 97.6 | 61.6 | 36.869 |

### heldout_payments_struct: recall by gold label

| tier:label | n | @50 | @90 |
|---|---:|---:|---:|
| institution:direct:account_number | 5 | 100.0 | 100.0 |
| institution:direct:bank_routing_number | 207 | 100.0 | 100.0 |
| institution:direct:phone_number | 12 | 100.0 | 100.0 |
| institution:direct:street_address | 104 | 100.0 | 100.0 |
| institution:direct:swift_bic | 388 | 100.0 | 99.5 |
| institution:direct:tax_id | 60 | 100.0 | 100.0 |
| institution:indirect:city | 161 | 99.4 | 99.4 |
| institution:indirect:company | 324 | 95.7 | 92.9 |
| institution:indirect:postcode | 71 | 100.0 | 100.0 |
| institution:indirect:state | 32 | 100.0 | 100.0 |
| party:direct:account_number | 271 | 100.0 | 99.6 |
| party:direct:customer_id | 31 | 100.0 | 96.8 |
| party:direct:date_of_birth | 83 | 100.0 | 100.0 |
| party:direct:email | 165 | 100.0 | 100.0 |
| party:direct:employee_id | 112 | 100.0 | 97.3 |
| party:direct:first_name | 76 | 100.0 | 100.0 |
| party:direct:iban | 256 | 100.0 | 100.0 |
| party:direct:last_name | 73 | 100.0 | 100.0 |
| party:direct:name | 469 | 98.9 | 98.5 |
| party:direct:national_id | 49 | 100.0 | 98.0 |
| party:direct:passport_number | 2 | 100.0 | 100.0 |
| party:direct:phone_number | 83 | 100.0 | 100.0 |
| party:direct:ssn | 68 | 100.0 | 100.0 |
| party:direct:street_address | 254 | 100.0 | 96.9 |
| party:direct:user_name | 31 | 83.9 | 83.9 |
| party:indirect:city | 222 | 97.8 | 97.8 |
| party:indirect:company | 195 | 94.9 | 90.3 |
| party:indirect:date | 462 | 100.0 | 100.0 |
| party:indirect:date_time | 125 | 100.0 | 92.0 |
| party:indirect:occupation | 73 | 98.6 | 98.6 |
| party:indirect:postcode | 192 | 100.0 | 93.2 |
| party:indirect:state | 90 | 87.8 | 87.8 |

## Reading these numbers

- Recall is already near ceiling on both roles: the shipped rules and models catch almost every party value and every institution identifier. Remaining direct misses are mostly party names inside FIX / EDIFACT / MT940 `:86:` fields, FIX trader ids (`user_name`) and a few street addresses at @90.
- Precision is the problem H4 targets: char precision is about 43% with all gold and about 32% with party-only gold. All institution direct values (BICs, routing numbers, employer / payer EINs, branch addresses, nostro accounts) are redacted today, so under party-only gold every one of them becomes a false positive; most remaining FPs are references and codes the dictionary lists as never-redact (MsgId, UETR, LEIs, ISINs, trace numbers, amounts).
- "Institution spans redacted" counts institution gold spans with at least 50% of their characters masked: what a role-scoped parser could stop redacting if the owner rules them non-personal. Until then they stay gold direct (recall first).
- Party / institution is positional (see research/data/DATASHEET.md, "Structured-payments pack for H4"); company names of parties are `company` (indirect) in both roles.
