# redactd benchmark report

Generated 2026-12-26 20:21 UTC · mode **standard** · shipped `redactd.pipeline.Pipeline` · 4 worker processes × 1 thread · total wall time 2.0 min

Recall = share of gold identifiers with ≥50% / ≥90% of their characters redacted. Precision = share of redacted characters that fall inside a gold span (Gretel leaves real PII unlabelled, so its precision understates reality). *Raw* uses dataset labels as-is; *policy* removes gold spans that are template placeholders and, for organisation labels only, generic phrases and public bodies (`bench/gold_policy.py`).

**Held-out** sets are never used to tune rules, thresholds or prompts. **Dev** sets are. The **regression** set (hand-built hard cases) was written by us and rules were fixed against it, so it shows that known hard cases pass, not how unseen text behaves.

## Summary

| Set | Role | Docs | Direct ≥50 raw | Direct ≥90 raw | Indirect ≥50 raw | Indirect ≥90 raw | Prec raw | Direct ≥50 pol | Direct ≥90 pol | Indirect ≥50 pol | Indirect ≥90 pol | Prec pol |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| eval_gretel_fin | dev | 200 | 99.3 | 98.4 | 96.2 | 95.1 | 40.1 | 99.6 | 99.3 | 100.0 | 99.4 | 38.4 |
| eval_nemotron_fin | dev | 300 | 99.9 | 99.9 | 97.3 | 97.1 | 81.5 | 99.9 | 99.9 | 98.3 | 98.2 | 81.4 |
| dev_nemotron_fin_structured | dev | 200 | 99.7 | 99.5 | 94.0 | 91.9 | 77.9 | 99.7 | 99.5 | 98.1 | 97.4 | 77.7 |
| dev_nemotron_med | dev | 200 | 99.9 | 99.8 | 95.2 | 94.5 | 65.9 | 99.9 | 99.8 | 97.3 | 96.7 | 65.9 |
| dev_work | dev | 200 | 100.0 | 99.9 | 99.8 | 98.7 | 81.4 | 100.0 | 99.9 | 99.9 | 98.8 | 81.3 |
| dev_finance_v2 | dev | 200 | 98.9 | 98.7 | 99.3 | 99.1 | 72.6 | 98.9 | 98.7 | 99.3 | 99.1 | 72.6 |
| dev_work_hard | dev | 200 | 99.1 | 98.0 | 100.0 | 100.0 | 78.0 | 99.2 | 98.0 | 100.0 | 100.0 | 78.0 |
| dev_finance_hard | dev | 200 | 99.8 | 99.5 | 98.8 | 97.7 | 68.9 | 99.8 | 99.5 | 98.8 | 97.7 | 68.9 |
| dev_payments_struct | dev | 200 | 99.7 | 99.5 | 99.6 | 99.4 | 64.7 | 99.7 | 99.5 | 99.6 | 99.4 | 64.7 |

## Leak regression (A3)

`leak_check` must be empty for every rendered document. *Gold direct values in output* is a raw string search of the redacted output for every gold DIRECT value; it counts every miss and also short values that survive as substrings of unrelated words.

| Set | leak_check failures | Gold direct values still in output | of | Docs affected |
|---|---:|---:|---:|---:|
| eval_gretel_fin | 0 | 3 | 513 | 3 / 200 |
| eval_nemotron_fin | 0 | 1 | 1270 | 1 / 300 |
| dev_nemotron_fin_structured | 0 | 1 | 824 | 1 / 200 |
| dev_nemotron_med | 0 | 1 | 863 | 1 / 200 |
| dev_work | 0 | 0 | 1722 | 0 / 200 |
| dev_finance_v2 | 0 | 23 | 2106 | 7 / 200 |
| dev_work_hard | 0 | 23 | 2373 | 18 / 200 |
| dev_finance_hard | 0 | 7 | 1828 | 7 / 200 |
| dev_payments_struct | 0 | 8 | 2730 | 8 / 200 |

## Entity-level and span metrics (`bench/score.py`, raw labels)

All-mentions recall: gold mentions grouped by exact string within a document; an entity counts only if every mention is ≥50% redacted (TAB-style, lower bound). Doc-direct: share of documents with every direct identifier caught.

| Set | Direct all-mentions | Indirect all-mentions | Doc-direct | Span P | FP / 1k chars | Type acc |
|---|---:|---:|---:|---:|---:|---:|
| eval_gretel_fin | 99.2 | 97.7 | 97.7 | 31.4 | 7.654 | 93.8 |
| eval_nemotron_fin | 99.9 | 98.2 | 99.7 | 78.8 | 2.65 | 95.7 |
| dev_nemotron_fin_structured | 99.9 | 93.8 | 99.5 | 77.6 | 2.167 | 93.4 |
| dev_nemotron_med | 99.9 | 96.3 | 99.5 | 66.4 | 5.283 | 92.7 |
| dev_work | 99.9 | 99.8 | 99.5 | 70.3 | 11.002 | 97.7 |
| dev_finance_v2 | 98.9 | 99.3 | 96.0 | 63.6 | 12.89 | 93.7 |
| dev_work_hard | 99.2 | 100.0 | 92.5 | 68.9 | 12.308 | 93.5 |
| dev_finance_hard | 99.8 | 98.8 | 98.5 | 55.0 | 20.354 | 91.5 |
| dev_payments_struct | 99.7 | 99.6 | 96.0 | 56.5 | 11.117 | 83.2 |

## Latency (per document, measured inside the worker; all workers busy)

| Set | mean chars | p50 ms | p95 ms | p99 ms | ms / 1k chars | stage share |
|---|---:|---:|---:|---:|---:|---|
| eval_gretel_fin | 1481 | 325 | 1050 | 1291 | 253 | rules 1%, distilled 99%, finalize 1% |
| eval_nemotron_fin | 615 | 90 | 224 | 340 | 179 | rules 1%, distilled 98%, finalize 1% |
| dev_nemotron_fin_structured | 1031 | 185 | 942 | 1546 | 256 | rules 1%, distilled 99%, finalize 0% |
| dev_nemotron_med | 665 | 82 | 318 | 949 | 189 | rules 1%, distilled 99%, finalize 1% |
| dev_work | 809 | 129 | 389 | 1098 | 213 | rules 1%, distilled 98%, finalize 1% |
| dev_finance_v2 | 688 | 130 | 871 | 1116 | 281 | rules 1%, distilled 99%, finalize 1% |
| dev_work_hard | 705 | 126 | 288 | 344 | 212 | rules 1%, distilled 98%, finalize 1% |
| dev_finance_hard | 558 | 103 | 213 | 249 | 205 | rules 1%, distilled 98%, finalize 1% |
| dev_payments_struct | 1472 | 282 | 2540 | 3097 | 492 | rules 0%, distilled 99%, finalize 0% |

## eval_gretel_fin (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| NAME | 304 | 99.7 | 98.7 |
| ORG | 284 | 95.1 | 94.0 |
| ADDRESS | 200 | 99.5 | 99.0 |
| DATE | 94 | 100.0 | 98.9 |
| CONTACT | 69 | 98.6 | 95.7 |
| FIN_ID | 65 | 96.9 | 96.9 |
| GOV_ID | 19 | 100.0 | 100.0 |
| NETWORK | 11 | 100.0 | 100.0 |
| SECRET | 11 | 100.0 | 100.0 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| indirect:company | 284 | 95.1 | 94.0 |
| direct:name | 271 | 99.6 | 98.5 |
| direct:street_address | 191 | 99.5 | 99.0 |
| indirect:date | 68 | 100.0 | 100.0 |
| direct:email | 36 | 100.0 | 100.0 |
| direct:phone_number | 33 | 97.0 | 90.9 |
| direct:first_name | 31 | 100.0 | 100.0 |
| indirect:time | 13 | 100.0 | 92.3 |
| direct:account_pin | 12 | 100.0 | 100.0 |
| direct:date_of_birth | 11 | 100.0 | 100.0 |
| direct:credit_card_security_code | 10 | 80.0 | 80.0 |
| direct:employee_id | 10 | 100.0 | 100.0 |
| direct:local_latlng | 9 | 100.0 | 100.0 |
| direct:customer_id | 9 | 100.0 | 100.0 |
| direct:ssn | 8 | 100.0 | 100.0 |
| direct:passport_number | 8 | 100.0 | 100.0 |
| direct:credit_card_number | 7 | 100.0 | 100.0 |
| direct:ipv4 | 7 | 100.0 | 100.0 |
| direct:password | 7 | 100.0 | 100.0 |
| direct:swift_bic_code | 6 | 100.0 | 100.0 |
| direct:iban | 6 | 100.0 | 100.0 |
| direct:ipv6 | 4 | 100.0 | 100.0 |
| direct:api_key | 4 | 100.0 | 100.0 |
| direct:bank_routing_number | 3 | 100.0 | 100.0 |
| direct:driver_license_number | 3 | 100.0 | 100.0 |
| indirect:date_time | 2 | 100.0 | 100.0 |
| direct:bban | 2 | 100.0 | 100.0 |
| direct:last_name | 1 | 100.0 | 100.0 |
| direct:user_name | 1 | 100.0 | 100.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| Loan Application | 101 | 100.0 | 100.0 |
| BAI Format | 50 | 96.0 | 96.0 |
| SWIFT Message | 47 | 100.0 | 100.0 |
| Policyholder's Report | 43 | 100.0 | 95.3 |
| IT support ticket | 39 | 97.4 | 97.4 |
| Customer support conversational log | 37 | 100.0 | 100.0 |
| Customer Agreement | 35 | 100.0 | 100.0 |
| Payment Confirmation | 31 | 96.8 | 96.8 |
| Audit Report | 31 | 100.0 | 100.0 |
| EDI | 31 | 100.0 | 100.0 |
| Supply Chain Management Agreement | 29 | 100.0 | 100.0 |
| FIX Protocol | 29 | 100.0 | 100.0 |
| Bill of Lading | 29 | 100.0 | 100.0 |
| Financial Risk Assessment | 25 | 100.0 | 96.0 |
| Regulatory Compliance Guide | 25 | 84.0 | 80.0 |
| Insurance Policy | 24 | 100.0 | 100.0 |
| Trade Confirmation | 23 | 100.0 | 100.0 |
| CSV | 21 | 100.0 | 100.0 |
| Financial Disclosure Statement | 21 | 100.0 | 100.0 |
| Compliance Certificate | 21 | 100.0 | 95.2 |
| MT940 | 17 | 100.0 | 100.0 |
| Employment Contract | 17 | 100.0 | 100.0 |
| Credit Card Statement | 16 | 100.0 | 100.0 |
| Email | 16 | 100.0 | 87.5 |
| Health Insurance Claim Form | 16 | 100.0 | 100.0 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| Loan Application | 16 | 77 | 100.0 | 100.0 | 100.0 | 55.9 | 6.284 |
| BAI Format | 10 | 30 | 93.3 | 95.2 | 100.0 | 29.8 | 25.496 |
| IT support ticket | 10 | 31 | 100.0 | 100.0 | 87.5 | 32.4 | 7.196 |
| FIX Protocol | 8 | 24 | 100.0 | 100.0 | 100.0 | 26.2 | 25.192 |
| EDI | 7 | 24 | 100.0 | 100.0 | 100.0 | 36.2 | 19.723 |
| Policyholder's Report | 7 | 36 | 100.0 | 100.0 | 100.0 | 56.5 | 3.556 |
| SWIFT Message | 7 | 33 | 100.0 | 100.0 | 100.0 | 39.4 | 23.917 |
| Customer support conversational log | 6 | 35 | 100.0 | 100.0 | 100.0 | 31.3 | 7.152 |
| Audit Report | 5 | 4 | 100.0 | 100.0 | 100.0 | 40.5 | 3.801 |
| CSV | 5 | 21 | 100.0 | 100.0 | – | 36.8 | 41.546 |
| Payment Confirmation | 5 | 21 | 95.2 | 94.1 | 100.0 | 49.5 | 8.996 |
| Annual Report | 4 | 4 | 100.0 | 100.0 | 100.0 | 18.4 | 10.054 |
| Bill of Lading | 4 | 16 | 100.0 | 100.0 | 100.0 | 42.1 | 15.88 |
| Customer Agreement | 4 | 22 | 100.0 | 100.0 | 100.0 | 48.7 | 4.554 |
| Dispute Resolution Policy | 4 | 11 | 100.0 | 100.0 | 100.0 | 18.5 | 8.435 |
| Employment Contract | 4 | 14 | 100.0 | 100.0 | 100.0 | 36.0 | 5.506 |
| FpML | 4 | 7 | 100.0 | 100.0 | 100.0 | 25.7 | 8.364 |
| Insurance Policy | 4 | 11 | 100.0 | 100.0 | 100.0 | 52.8 | 5.488 |
| Investment Prospectus | 4 | 5 | 100.0 | 100.0 | 100.0 | 39.5 | 2.961 |
| Privacy Policy | 4 | 12 | 100.0 | 100.0 | – | 35.6 | 2.686 |
| Regulatory Compliance Guide | 4 | 9 | 100.0 | 100.0 | 75.0 | 48.1 | 3.681 |
| Safety Data Sheet | 4 | 8 | 100.0 | 100.0 | 100.0 | 42.9 | 3.92 |
| Supply Chain Management Agreement | 4 | 15 | 100.0 | 100.0 | 100.0 | 63.3 | 2.77 |
| Compliance Certificate | 3 | 10 | 100.0 | 100.0 | 100.0 | 40.6 | 6.639 |
| Corporate Governance Guidelines | 3 | 6 | 100.0 | 100.0 | 100.0 | 18.0 | 8.927 |
| Email | 3 | 11 | 100.0 | 100.0 | 100.0 | 30.3 | 8.637 |
| Financial Regulatory Compliance Report | 3 | 12 | 100.0 | 100.0 | – | 57.5 | 1.642 |
| Financial Risk Assessment | 3 | 1 | 100.0 | 100.0 | 100.0 | 80.1 | 1.421 |
| Financial Statement | 3 | 4 | 75.0 | 75.0 | 100.0 | 41.9 | 2.54 |
| Real Estate Loan Agreement | 3 | 11 | 100.0 | 100.0 | 100.0 | 67.3 | 2.008 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 24078 | 49.8 |
| tier:indirect | 21626 | 25.7 |
| ADDRESS | 9241 | 60.8 |
| DEMOGRAPHIC | 9118 | 2.4 |
| ORG | 8490 | 48.3 |
| NAME | 4904 | 81.7 |
| SECRET | 4036 | 5.8 |
| DATE | 4018 | 30.8 |
| CONTACT | 3309 | 33.4 |
| FIN_ID | 1900 | 29.9 |
| NETWORK | 400 | 60.0 |
| GOV_ID | 288 | 70.5 |

## eval_nemotron_fin (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| FIN_ID | 480 | 100.0 | 100.0 |
| NAME | 370 | 100.0 | 100.0 |
| ADDRESS | 265 | 99.6 | 99.6 |
| CONTACT | 262 | 99.6 | 99.6 |
| DATE | 221 | 99.1 | 99.1 |
| DEMOGRAPHIC | 141 | 94.3 | 94.3 |
| ORG | 127 | 100.0 | 100.0 |
| GOV_ID | 103 | 100.0 | 100.0 |
| NETWORK | 49 | 100.0 | 100.0 |
| SECRET | 34 | 100.0 | 100.0 |
| HEALTH | 17 | 58.8 | 52.9 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| direct:first_name | 194 | 100.0 | 100.0 |
| direct:account_number | 167 | 100.0 | 100.0 |
| direct:last_name | 144 | 100.0 | 100.0 |
| indirect:date | 137 | 98.5 | 98.5 |
| indirect:company_name | 127 | 100.0 | 100.0 |
| direct:email | 121 | 99.2 | 99.2 |
| direct:customer_id | 106 | 100.0 | 100.0 |
| direct:url | 81 | 100.0 | 100.0 |
| direct:street_address | 71 | 100.0 | 100.0 |
| indirect:country | 67 | 100.0 | 100.0 |
| direct:credit_debit_card | 64 | 100.0 | 100.0 |
| direct:bank_routing_number | 61 | 100.0 | 100.0 |
| indirect:state | 45 | 97.8 | 97.8 |
| direct:phone_number | 43 | 100.0 | 100.0 |
| indirect:city | 35 | 100.0 | 100.0 |
| direct:date_of_birth | 35 | 100.0 | 100.0 |
| indirect:occupation | 33 | 93.9 | 93.9 |
| direct:user_name | 32 | 100.0 | 100.0 |
| indirect:time | 31 | 100.0 | 100.0 |
| indirect:employment_status | 31 | 83.9 | 83.9 |
| direct:swift_bic | 29 | 100.0 | 100.0 |
| indirect:postcode | 28 | 100.0 | 100.0 |
| direct:ipv4 | 26 | 100.0 | 100.0 |
| direct:biometric_identifier | 26 | 100.0 | 100.0 |
| direct:ssn | 25 | 100.0 | 100.0 |
| direct:cvv | 23 | 100.0 | 100.0 |
| indirect:race_ethnicity | 20 | 100.0 | 100.0 |
| direct:health_plan_beneficiary_number | 19 | 100.0 | 100.0 |
| indirect:date_time | 18 | 100.0 | 100.0 |
| direct:http_cookie | 17 | 100.0 | 100.0 |
| direct:pin | 17 | 100.0 | 100.0 |
| indirect:blood_type | 17 | 58.8 | 52.9 |
| direct:fax_number | 17 | 100.0 | 100.0 |
| indirect:education_level | 14 | 92.9 | 92.9 |
| direct:tax_id | 14 | 100.0 | 100.0 |
| direct:password | 12 | 100.0 | 100.0 |
| indirect:county | 11 | 100.0 | 100.0 |
| direct:mac_address | 10 | 100.0 | 100.0 |
| direct:ipv6 | 10 | 100.0 | 100.0 |
| indirect:religious_belief | 10 | 100.0 | 100.0 |
| direct:employee_id | 9 | 100.0 | 100.0 |
| indirect:age | 8 | 100.0 | 100.0 |
| indirect:language | 8 | 100.0 | 100.0 |
| direct:coordinate | 8 | 100.0 | 100.0 |
| direct:medical_record_number | 8 | 100.0 | 100.0 |
| indirect:sexuality | 8 | 100.0 | 100.0 |
| indirect:political_view | 7 | 100.0 | 100.0 |
| direct:certificate_license_number | 7 | 100.0 | 100.0 |
| direct:api_key | 5 | 100.0 | 100.0 |
| direct:unique_id | 4 | 100.0 | 100.0 |
| direct:device_identifier | 3 | 100.0 | 100.0 |
| indirect:gender | 2 | 100.0 | 100.0 |
| direct:vehicle_identifier | 2 | 100.0 | 100.0 |
| direct:license_plate | 2 | 100.0 | 100.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| Title Deed | 58 | 100.0 | 100.0 |
| Investment Strategy | 35 | 100.0 | 100.0 |
| transfusion compatibility chart | 28 | 75.0 | 71.4 |
| Client Banking Information Sheet | 27 | 100.0 | 100.0 |
| Affidavit of No Encumbrance | 26 | 96.2 | 96.2 |
| Tax Documentation | 25 | 100.0 | 100.0 |
| Home Inspection Report | 24 | 100.0 | 100.0 |
| Fund Prospectus | 24 | 100.0 | 100.0 |
| Premium Invoice | 24 | 100.0 | 100.0 |
| Business Contact Information Sheet | 23 | 100.0 | 100.0 |
| Network Configuration File | 23 | 100.0 | 100.0 |
| Investment Roadmap | 22 | 100.0 | 100.0 |
| Risk Management Plan | 22 | 100.0 | 100.0 |
| Tax Information Form | 20 | 100.0 | 100.0 |
| Investment Memorandum | 20 | 100.0 | 100.0 |
| Power of Attorney | 19 | 100.0 | 100.0 |
| Bank Account Opening | 18 | 100.0 | 100.0 |
| Legal Correspondence Cover Page | 18 | 100.0 | 100.0 |
| Loan Application | 18 | 100.0 | 100.0 |
| Tax Exemption Form | 17 | 100.0 | 100.0 |
| Loan Agreement | 17 | 100.0 | 100.0 |
| Financial Solutions | 17 | 100.0 | 100.0 |
| Debit Card Policy | 17 | 100.0 | 100.0 |
| Policy Renewal Form | 17 | 100.0 | 100.0 |
| School Registration Form | 17 | 100.0 | 100.0 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| Investment Strategy | 6 | 16 | 100.0 | 100.0 | 100.0 | 84.3 | 1.761 |
| Client Banking Information Sheet | 5 | 24 | 100.0 | 100.0 | 100.0 | 89.2 | 0.826 |
| Network Configuration File | 5 | 22 | 100.0 | 100.0 | 100.0 | 93.1 | 2.711 |
| Tax Information Form | 4 | 16 | 100.0 | 100.0 | 100.0 | 84.7 | 2.461 |
| Title Deed | 4 | 30 | 100.0 | 100.0 | 100.0 | 85.4 | 1.262 |
| Bank Account Setup Form | 3 | 14 | 100.0 | 100.0 | 100.0 | 85.7 | 2.625 |
| Business Contact Information Sheet | 3 | 15 | 100.0 | 100.0 | 100.0 | 90.1 | 1.505 |
| Financial Solutions | 3 | 13 | 100.0 | 100.0 | 100.0 | 78.2 | 1.207 |
| Fund Prospectus | 3 | 14 | 100.0 | 100.0 | 100.0 | 62.8 | 2.603 |
| Funding Request | 3 | 12 | 100.0 | 100.0 | 100.0 | 72.9 | 2.242 |
| Home Inspection Report | 3 | 17 | 100.0 | 100.0 | 100.0 | 90.1 | 1.866 |
| Investment Roadmap | 3 | 13 | 100.0 | 100.0 | 100.0 | 85.4 | 2.291 |
| Premium Invoice | 3 | 17 | 100.0 | 100.0 | 100.0 | 78.1 | 1.706 |
| Risk Management Plan | 3 | 12 | 100.0 | 100.0 | 100.0 | 74.6 | 1.744 |
| Router DHCP Lease Log | 3 | 7 | 100.0 | 100.0 | 100.0 | 85.6 | 7.042 |
| Tax Documentation | 3 | 20 | 100.0 | 100.0 | 100.0 | 98.7 | 0.811 |
| Tax Form | 3 | 8 | 100.0 | 100.0 | 100.0 | 99.2 | 0.0 |
| Account Statement | 2 | 7 | 100.0 | 100.0 | 100.0 | 99.5 | 0.0 |
| Affidavit of No Encumbrance | 2 | 10 | 100.0 | 100.0 | 93.8 | 85.5 | 0.889 |
| Analytics Configuration File | 2 | 7 | 100.0 | 100.0 | – | 99.2 | 0.0 |
| Annual Report | 2 | 6 | 100.0 | 100.0 | 100.0 | 83.9 | 3.556 |
| Bank Account Opening | 2 | 12 | 100.0 | 100.0 | 100.0 | 80.2 | 3.663 |
| Browser Session Report | 2 | 10 | 100.0 | 100.0 | 100.0 | 95.5 | 1.908 |
| Catastrophe Plan | 2 | 6 | 100.0 | 100.0 | 100.0 | 68.9 | 3.712 |
| Client Advisory Note | 2 | 11 | 100.0 | 100.0 | 100.0 | 80.0 | 1.536 |
| Client Profile | 2 | 13 | 100.0 | 100.0 | 100.0 | 71.2 | 4.348 |
| Credit Authorization | 2 | 15 | 100.0 | 100.0 | 100.0 | 76.0 | 2.835 |
| Credit Card Disclosure | 2 | 10 | 100.0 | 100.0 | – | 91.5 | 2.911 |
| Credit Policy Document | 2 | 5 | 100.0 | 100.0 | 100.0 | 67.7 | 2.684 |
| Credit Score | 2 | 8 | 100.0 | 100.0 | 100.0 | 96.5 | 0.86 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 24597 | 93.5 |
| tier:indirect | 11653 | 56.1 |
| CONTACT | 9055 | 99.3 |
| DEMOGRAPHIC | 6050 | 28.8 |
| FIN_ID | 5169 | 97.5 |
| ORG | 3199 | 76.7 |
| ADDRESS | 3183 | 88.7 |
| NAME | 2887 | 86.1 |
| DATE | 2404 | 97.4 |
| SECRET | 2221 | 76.8 |
| GOV_ID | 1115 | 93.5 |
| NETWORK | 967 | 93.2 |

## dev_nemotron_fin_structured (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| FIN_ID | 378 | 99.2 | 99.2 |
| NAME | 310 | 100.0 | 100.0 |
| DATE | 274 | 97.8 | 94.9 |
| ADDRESS | 189 | 93.1 | 92.1 |
| CONTACT | 171 | 100.0 | 100.0 |
| ORG | 135 | 99.3 | 99.3 |
| GOV_ID | 98 | 100.0 | 99.0 |
| DEMOGRAPHIC | 84 | 81.0 | 77.4 |
| SECRET | 25 | 100.0 | 96.0 |
| NETWORK | 19 | 100.0 | 100.0 |
| HEALTH | 14 | 100.0 | 100.0 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| indirect:date | 193 | 97.4 | 93.3 |
| direct:first_name | 164 | 100.0 | 100.0 |
| indirect:company_name | 135 | 99.3 | 99.3 |
| direct:last_name | 124 | 100.0 | 100.0 |
| direct:account_number | 121 | 100.0 | 100.0 |
| direct:customer_id | 86 | 100.0 | 100.0 |
| direct:email | 82 | 100.0 | 100.0 |
| direct:street_address | 59 | 100.0 | 100.0 |
| direct:credit_debit_card | 56 | 100.0 | 100.0 |
| direct:url | 50 | 100.0 | 100.0 |
| direct:bank_routing_number | 46 | 100.0 | 100.0 |
| indirect:country | 35 | 100.0 | 100.0 |
| direct:phone_number | 31 | 100.0 | 100.0 |
| direct:date_of_birth | 30 | 100.0 | 100.0 |
| indirect:occupation | 29 | 55.2 | 55.2 |
| indirect:time | 28 | 100.0 | 100.0 |
| indirect:state | 28 | 89.3 | 89.3 |
| direct:ssn | 27 | 100.0 | 100.0 |
| direct:cvv | 27 | 88.9 | 88.9 |
| direct:biometric_identifier | 25 | 100.0 | 100.0 |
| indirect:city | 23 | 100.0 | 95.7 |
| indirect:date_time | 23 | 95.7 | 95.7 |
| indirect:county | 22 | 54.5 | 50.0 |
| direct:user_name | 22 | 100.0 | 100.0 |
| indirect:postcode | 19 | 100.0 | 100.0 |
| direct:pin | 16 | 100.0 | 100.0 |
| indirect:employment_status | 15 | 86.7 | 86.7 |
| direct:medical_record_number | 15 | 100.0 | 100.0 |
| indirect:blood_type | 14 | 100.0 | 100.0 |
| direct:swift_bic | 13 | 100.0 | 100.0 |
| direct:password | 12 | 100.0 | 91.7 |
| indirect:race_ethnicity | 11 | 100.0 | 90.9 |
| direct:ipv4 | 10 | 100.0 | 100.0 |
| direct:http_cookie | 9 | 100.0 | 100.0 |
| direct:health_plan_beneficiary_number | 8 | 100.0 | 100.0 |
| direct:employee_id | 8 | 100.0 | 100.0 |
| direct:fax_number | 8 | 100.0 | 100.0 |
| indirect:language | 8 | 87.5 | 87.5 |
| direct:tax_id | 8 | 100.0 | 100.0 |
| indirect:religious_belief | 6 | 100.0 | 66.7 |
| direct:certificate_license_number | 6 | 100.0 | 100.0 |
| direct:national_id | 6 | 100.0 | 83.3 |
| direct:ipv6 | 5 | 100.0 | 100.0 |
| direct:unique_id | 5 | 100.0 | 100.0 |
| indirect:age | 5 | 100.0 | 100.0 |
| indirect:gender | 4 | 100.0 | 100.0 |
| direct:api_key | 4 | 100.0 | 100.0 |
| direct:coordinate | 3 | 100.0 | 100.0 |
| indirect:education_level | 3 | 100.0 | 100.0 |
| indirect:political_view | 3 | 100.0 | 100.0 |
| direct:device_identifier | 2 | 100.0 | 100.0 |
| direct:mac_address | 2 | 100.0 | 100.0 |
| direct:vehicle_identifier | 2 | 100.0 | 100.0 |
| direct:license_plate | 1 | 100.0 | 100.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| Risk Assessment | 33 | 100.0 | 100.0 |
| Affidavit of No Unpaid Assessments | 32 | 96.9 | 96.9 |
| Investment Strategy | 29 | 100.0 | 100.0 |
| Credit Policy Document | 27 | 100.0 | 100.0 |
| Trade Authorization | 26 | 88.5 | 88.5 |
| Medical Records Release Form | 25 | 100.0 | 100.0 |
| Investment Policy Statement | 24 | 100.0 | 100.0 |
| Investment Objectives | 22 | 100.0 | 100.0 |
| Market Analysis Report | 22 | 90.9 | 86.4 |
| Insurance Endorsement | 22 | 100.0 | 95.5 |
| Investment Forecast | 22 | 100.0 | 100.0 |
| Investment Review | 22 | 86.4 | 81.8 |
| System Diagnostic Log | 22 | 100.0 | 100.0 |
| blood bank inventory record | 21 | 90.5 | 90.5 |
| Account Closing Form | 21 | 100.0 | 100.0 |
| Quitclaim Deed | 20 | 95.0 | 90.0 |
| Incident Report | 20 | 100.0 | 100.0 |
| Investment Proposal | 20 | 100.0 | 100.0 |
| Insurance Compliance Report | 19 | 100.0 | 100.0 |
| Driver License | 19 | 100.0 | 100.0 |
| Debt Settlement Plan | 19 | 100.0 | 100.0 |
| Affidavit of No Unpaid Liabilities | 19 | 89.5 | 89.5 |
| Reinsurance Agreement | 19 | 100.0 | 100.0 |
| Affidavit of Title | 18 | 100.0 | 100.0 |
| clinical trial participant biometric file | 17 | 100.0 | 100.0 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| Risk Assessment | 4 | 18 | 100.0 | 100.0 | 100.0 | 87.4 | 0.711 |
| Disability Claim | 3 | 15 | 100.0 | 100.0 | 100.0 | 81.3 | 2.503 |
| Insurance Endorsement | 3 | 7 | 100.0 | 100.0 | 100.0 | 78.2 | 1.489 |
| Investment Objectives | 3 | 16 | 100.0 | 100.0 | 100.0 | 77.1 | 2.208 |
| Investment Strategy | 3 | 16 | 100.0 | 100.0 | 100.0 | 95.5 | 0.286 |
| Medical Records Release Form | 3 | 24 | 100.0 | 100.0 | 100.0 | 81.0 | 1.233 |
| API biometric identifier payload | 2 | 11 | 100.0 | 100.0 | 100.0 | 78.3 | 10.959 |
| Account Closing Form | 2 | 17 | 100.0 | 100.0 | 100.0 | 87.0 | 1.485 |
| Account Statement | 2 | 7 | 100.0 | 100.0 | 100.0 | 89.0 | 0.685 |
| Bank Account Closure | 2 | 13 | 100.0 | 100.0 | 100.0 | 93.7 | 0.0 |
| Client Advisory Report | 2 | 11 | 100.0 | 100.0 | 100.0 | 85.8 | 0.679 |
| Client Communication Log | 2 | 5 | 100.0 | 100.0 | 100.0 | 73.2 | 5.025 |
| Cookie Consent Record | 2 | 8 | 100.0 | 100.0 | 100.0 | 46.5 | 8.604 |
| Credit Policy Document | 2 | 25 | 100.0 | 100.0 | 100.0 | 68.1 | 3.893 |
| Debit Card Cancellation Form | 2 | 10 | 100.0 | 100.0 | 100.0 | 89.6 | 0.986 |
| Debt Settlement Plan | 2 | 15 | 100.0 | 100.0 | 100.0 | 97.1 | 1.536 |
| Driver License | 2 | 16 | 100.0 | 100.0 | 100.0 | 97.9 | 0.0 |
| Financial Statement | 2 | 4 | 100.0 | 100.0 | 100.0 | 60.5 | 2.189 |
| Incident Report | 2 | 15 | 100.0 | 100.0 | 100.0 | 89.8 | 2.324 |
| Insurance Claim Form | 2 | 6 | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| Insurance Claim Summary | 2 | 6 | 100.0 | 100.0 | 75.0 | 87.4 | 0.752 |
| Insurance Compliance Report | 2 | 9 | 100.0 | 100.0 | 100.0 | 80.7 | 1.63 |
| Investment Forecast | 2 | 7 | 100.0 | 100.0 | 100.0 | 87.6 | 0.843 |
| Investment Policy Statement | 2 | 18 | 100.0 | 100.0 | 100.0 | 65.5 | 3.182 |
| Investment Proposal | 2 | 13 | 100.0 | 100.0 | 100.0 | 82.0 | 0.983 |
| Investment Review | 2 | 14 | 78.6 | 88.9 | 100.0 | 57.9 | 4.17 |
| Manual Payment Request | 2 | 9 | 100.0 | 100.0 | 100.0 | 69.4 | 4.154 |
| Market Analysis | 2 | 7 | 100.0 | 100.0 | 100.0 | 97.6 | 0.501 |
| Market Analysis Report | 2 | 6 | 100.0 | 100.0 | 87.5 | 100.0 | 0.0 |
| Quitclaim Deed | 2 | 14 | 100.0 | 100.0 | 83.3 | 62.5 | 8.107 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 17730 | 91.8 |
| tier:indirect | 11633 | 56.3 |
| CONTACT | 6234 | 96.6 |
| ORG | 5225 | 55.6 |
| FIN_ID | 4132 | 94.3 |
| DEMOGRAPHIC | 3314 | 23.5 |
| DATE | 3088 | 92.6 |
| ADDRESS | 2379 | 82.6 |
| NAME | 2187 | 91.3 |
| SECRET | 1478 | 74.7 |
| GOV_ID | 960 | 98.2 |
| NETWORK | 360 | 97.2 |
| HEALTH | 6 | 100.0 |

## dev_nemotron_med (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| NAME | 488 | 99.8 | 99.8 |
| GOV_ID | 303 | 100.0 | 99.7 |
| DEMOGRAPHIC | 224 | 96.4 | 95.5 |
| DATE | 220 | 97.3 | 97.3 |
| CONTACT | 102 | 100.0 | 100.0 |
| ADDRESS | 77 | 88.3 | 88.3 |
| FIN_ID | 56 | 100.0 | 100.0 |
| HEALTH | 55 | 98.2 | 96.4 |
| ORG | 41 | 100.0 | 100.0 |
| SECRET | 8 | 100.0 | 100.0 |
| NETWORK | 5 | 100.0 | 100.0 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| direct:first_name | 310 | 99.7 | 99.7 |
| direct:last_name | 175 | 100.0 | 100.0 |
| direct:medical_record_number | 172 | 100.0 | 99.4 |
| direct:date_of_birth | 107 | 100.0 | 100.0 |
| indirect:date | 86 | 96.5 | 96.5 |
| indirect:occupation | 83 | 92.8 | 90.4 |
| direct:health_plan_beneficiary_number | 78 | 100.0 | 100.0 |
| indirect:blood_type | 55 | 98.2 | 96.4 |
| indirect:gender | 50 | 100.0 | 100.0 |
| direct:email | 49 | 100.0 | 100.0 |
| indirect:company_name | 41 | 100.0 | 100.0 |
| direct:phone_number | 38 | 100.0 | 100.0 |
| indirect:age | 26 | 100.0 | 100.0 |
| direct:certificate_license_number | 25 | 100.0 | 100.0 |
| indirect:county | 24 | 62.5 | 62.5 |
| direct:biometric_identifier | 19 | 100.0 | 100.0 |
| direct:street_address | 15 | 100.0 | 100.0 |
| indirect:time | 15 | 86.7 | 86.7 |
| indirect:race_ethnicity | 14 | 100.0 | 100.0 |
| direct:employee_id | 14 | 100.0 | 100.0 |
| indirect:city | 14 | 100.0 | 100.0 |
| indirect:employment_status | 14 | 92.9 | 92.9 |
| indirect:state | 12 | 100.0 | 100.0 |
| indirect:date_time | 12 | 91.7 | 91.7 |
| indirect:language | 12 | 100.0 | 100.0 |
| indirect:religious_belief | 10 | 100.0 | 100.0 |
| direct:unique_id | 10 | 100.0 | 100.0 |
| direct:url | 9 | 100.0 | 100.0 |
| indirect:country | 8 | 100.0 | 100.0 |
| direct:ssn | 7 | 100.0 | 100.0 |
| direct:credit_debit_card | 7 | 100.0 | 100.0 |
| indirect:sexuality | 7 | 100.0 | 100.0 |
| direct:fax_number | 6 | 100.0 | 100.0 |
| direct:password | 6 | 100.0 | 100.0 |
| direct:cvv | 6 | 100.0 | 100.0 |
| direct:swift_bic | 6 | 100.0 | 100.0 |
| indirect:education_level | 6 | 83.3 | 83.3 |
| direct:device_identifier | 5 | 100.0 | 100.0 |
| direct:pin | 4 | 100.0 | 100.0 |
| direct:customer_id | 4 | 100.0 | 100.0 |
| direct:bank_routing_number | 4 | 100.0 | 100.0 |
| indirect:postcode | 4 | 100.0 | 100.0 |
| direct:user_name | 3 | 100.0 | 100.0 |
| direct:tax_id | 2 | 100.0 | 100.0 |
| indirect:political_view | 2 | 100.0 | 100.0 |
| direct:http_cookie | 2 | 100.0 | 100.0 |
| direct:account_number | 1 | 100.0 | 100.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| Health Insurance Card | 47 | 100.0 | 100.0 |
| Medical Certificate | 44 | 95.5 | 95.5 |
| Emergency Information Form | 43 | 100.0 | 100.0 |
| Wellness Plan | 39 | 97.4 | 97.4 |
| Chronic Disease Management Plan | 37 | 100.0 | 100.0 |
| Age Verification | 35 | 100.0 | 100.0 |
| Advance Directive | 34 | 73.5 | 73.5 |
| Health Questionnaire | 33 | 100.0 | 100.0 |
| Healthcare Benefits Summary | 33 | 100.0 | 100.0 |
| Referral Letter | 33 | 100.0 | 100.0 |
| Immunization Record | 33 | 100.0 | 100.0 |
| Healthcare Proxy Form | 33 | 100.0 | 100.0 |
| Care Coordination Plan | 33 | 100.0 | 100.0 |
| Employment Contract | 33 | 100.0 | 100.0 |
| school biometric access profile | 32 | 100.0 | 100.0 |
| Therapy Progress Notes | 32 | 100.0 | 100.0 |
| Respite Care Plan | 30 | 100.0 | 100.0 |
| Surgical Record | 28 | 92.9 | 92.9 |
| Palliative Care Plan | 27 | 100.0 | 100.0 |
| Substance Abuse Treatment Plan | 26 | 100.0 | 100.0 |
| Arthritis Management Plan | 24 | 100.0 | 95.8 |
| SWIFT Code Document | 24 | 100.0 | 100.0 |
| Alzheimer's Care Plan | 24 | 100.0 | 100.0 |
| Discharge Summary | 24 | 100.0 | 100.0 |
| Health Screening Form | 23 | 100.0 | 100.0 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| Health Insurance Card | 8 | 37 | 100.0 | 100.0 | 100.0 | 80.4 | 2.783 |
| Emergency Information Form | 6 | 35 | 100.0 | 100.0 | 100.0 | 98.5 | 0.0 |
| Medical Certificate | 6 | 27 | 100.0 | 100.0 | 88.2 | 74.0 | 4.228 |
| Age Verification | 5 | 24 | 100.0 | 100.0 | 100.0 | 65.7 | 7.798 |
| Health Questionnaire | 5 | 21 | 100.0 | 100.0 | 100.0 | 94.9 | 1.139 |
| Healthcare Benefits Summary | 5 | 19 | 100.0 | 100.0 | 100.0 | 69.0 | 3.465 |
| Health Card | 4 | 16 | 100.0 | 100.0 | 100.0 | 77.1 | 6.579 |
| Immunization Record | 4 | 22 | 100.0 | 100.0 | 100.0 | 62.1 | 6.56 |
| SWIFT Code Document | 4 | 15 | 100.0 | 100.0 | 100.0 | 89.6 | 1.641 |
| school biometric access profile | 4 | 26 | 100.0 | 100.0 | 100.0 | 73.4 | 5.236 |
| Advance Directive | 3 | 17 | 100.0 | 100.0 | 47.1 | 47.5 | 8.699 |
| Allergy Information | 3 | 12 | 100.0 | 100.0 | 100.0 | 36.5 | 14.855 |
| Care Coordination Plan | 3 | 20 | 100.0 | 100.0 | 100.0 | 43.9 | 12.141 |
| Chronic Disease Management Plan | 3 | 28 | 100.0 | 100.0 | 100.0 | 76.7 | 2.179 |
| Credit Card Information | 3 | 12 | 100.0 | 100.0 | 100.0 | 83.3 | 2.556 |
| Discharge Summary | 3 | 16 | 100.0 | 100.0 | 100.0 | 75.4 | 6.205 |
| Health Screening Form | 3 | 17 | 100.0 | 100.0 | 100.0 | 85.9 | 2.494 |
| Healthcare Provider Agreement | 3 | 10 | 100.0 | 100.0 | 91.7 | 54.0 | 6.487 |
| Insurance Claim Form | 3 | 15 | 100.0 | 100.0 | 50.0 | 54.2 | 9.714 |
| Lab Report | 3 | 12 | 100.0 | 100.0 | 100.0 | 69.0 | 2.987 |
| Medical Blood Test Results | 3 | 12 | 100.0 | 100.0 | 100.0 | 48.2 | 6.206 |
| Medical Record | 3 | 8 | 100.0 | 100.0 | 100.0 | 79.7 | 6.088 |
| Medical Research Data | 3 | 12 | 100.0 | 100.0 | 100.0 | 61.8 | 6.254 |
| Respite Care Plan | 3 | 23 | 100.0 | 100.0 | 100.0 | 64.4 | 6.715 |
| Substance Abuse Treatment Plan | 3 | 22 | 100.0 | 100.0 | 100.0 | 52.4 | 4.616 |
| Wellness Plan | 3 | 27 | 100.0 | 100.0 | 91.7 | 54.2 | 4.18 |
| customer payment worksheet | 3 | 11 | 100.0 | 100.0 | 100.0 | 72.6 | 5.834 |
| lab specimen label | 3 | 15 | 100.0 | 100.0 | 100.0 | 78.7 | 1.393 |
| Allergy List | 2 | 7 | 100.0 | 100.0 | 100.0 | 77.2 | 4.476 |
| Alzheimer's Care Plan | 2 | 17 | 100.0 | 100.0 | 100.0 | 58.5 | 5.294 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:indirect | 12473 | 41.4 |
| tier:direct | 11311 | 92.9 |
| DEMOGRAPHIC | 8671 | 24.3 |
| NAME | 3233 | 91.5 |
| GOV_ID | 3030 | 98.1 |
| CONTACT | 3001 | 97.5 |
| DATE | 2423 | 91.6 |
| ORG | 1321 | 59.4 |
| ADDRESS | 982 | 77.8 |
| FIN_ID | 556 | 96.6 |
| SECRET | 461 | 65.3 |
| HEALTH | 58 | 100.0 |
| NETWORK | 48 | 100.0 |

## dev_work (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| NAME | 1749 | 99.9 | 99.9 |
| DATE | 986 | 100.0 | 98.2 |
| CONTACT | 478 | 100.0 | 100.0 |
| DEMOGRAPHIC | 340 | 98.8 | 98.2 |
| ORG | 297 | 100.0 | 100.0 |
| ADDRESS | 241 | 100.0 | 100.0 |
| FIN_ID | 144 | 100.0 | 100.0 |
| NETWORK | 48 | 100.0 | 97.9 |
| GOV_ID | 18 | 100.0 | 100.0 |
| SECRET | 16 | 100.0 | 93.8 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| direct:name | 1118 | 99.9 | 99.9 |
| indirect:date | 506 | 100.0 | 100.0 |
| direct:first_name | 421 | 100.0 | 100.0 |
| indirect:occupation | 304 | 99.7 | 99.7 |
| direct:email | 300 | 100.0 | 100.0 |
| indirect:company | 297 | 100.0 | 100.0 |
| indirect:date_time | 258 | 100.0 | 93.0 |
| indirect:time | 204 | 100.0 | 100.0 |
| direct:user_name | 189 | 100.0 | 100.0 |
| direct:phone_number | 178 | 100.0 | 100.0 |
| indirect:city | 145 | 100.0 | 100.0 |
| direct:employee_id | 104 | 100.0 | 100.0 |
| direct:street_address | 32 | 100.0 | 100.0 |
| indirect:state | 32 | 100.0 | 100.0 |
| indirect:postcode | 32 | 100.0 | 100.0 |
| direct:last_name | 21 | 100.0 | 100.0 |
| direct:date_of_birth | 18 | 100.0 | 100.0 |
| direct:ssn | 18 | 100.0 | 100.0 |
| indirect:gender | 18 | 100.0 | 100.0 |
| indirect:employment_status | 18 | 83.3 | 72.2 |
| direct:device_identifier | 16 | 100.0 | 93.8 |
| direct:ipv4 | 16 | 100.0 | 100.0 |
| direct:mac_address | 16 | 100.0 | 100.0 |
| direct:password | 16 | 100.0 | 93.8 |
| direct:account_number | 16 | 100.0 | 100.0 |
| direct:credit_debit_card | 14 | 100.0 | 100.0 |
| direct:bank_routing_number | 10 | 100.0 | 100.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| email_thread | 1256 | 99.9 | 98.5 |
| chat_log | 753 | 100.0 | 99.9 |
| meeting_notes | 465 | 100.0 | 100.0 |
| hr_record | 394 | 99.2 | 98.7 |
| comp_table | 313 | 100.0 | 100.0 |
| org_chart | 291 | 100.0 | 100.0 |
| offer_letter | 266 | 100.0 | 100.0 |
| perf_review | 219 | 100.0 | 100.0 |
| it_ticket | 184 | 99.5 | 98.9 |
| expense_report | 176 | 100.0 | 100.0 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| email_thread | 40 | 851 | 100.0 | 100.0 | 99.8 | 86.4 | 6.636 |
| chat_log | 30 | 387 | 100.0 | 100.0 | 100.0 | 83.5 | 11.734 |
| meeting_notes | 22 | 253 | 100.0 | 100.0 | 100.0 | 83.6 | 11.821 |
| comp_table | 18 | 188 | 100.0 | 100.0 | 100.0 | 71.0 | 25.623 |
| hr_record | 18 | 235 | 100.0 | 100.0 | 98.1 | 82.3 | 8.666 |
| it_ticket | 16 | 144 | 99.3 | 99.3 | 100.0 | 70.6 | 16.316 |
| perf_review | 16 | 137 | 100.0 | 100.0 | 100.0 | 63.3 | 14.67 |
| expense_report | 14 | 62 | 100.0 | 100.0 | 100.0 | 81.5 | 8.523 |
| offer_letter | 14 | 112 | 100.0 | 100.0 | 100.0 | 79.5 | 7.127 |
| org_chart | 12 | 134 | 100.0 | 100.0 | 100.0 | 84.6 | 18.902 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 44570 | 85.7 |
| tier:indirect | 31416 | 75.2 |
| NAME | 22701 | 97.6 |
| DATE | 13130 | 96.4 |
| CONTACT | 11828 | 98.4 |
| DEMOGRAPHIC | 11116 | 45.5 |
| ORG | 7170 | 82.5 |
| ADDRESS | 4499 | 48.2 |
| FIN_ID | 3633 | 37.0 |
| SECRET | 1121 | 16.0 |
| NETWORK | 491 | 100.0 |
| GOV_ID | 297 | 66.7 |

## dev_finance_v2 (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| ADDRESS | 1151 | 99.4 | 99.4 |
| FIN_ID | 713 | 96.8 | 96.4 |
| NAME | 572 | 99.8 | 99.8 |
| DATE | 558 | 100.0 | 100.0 |
| ORG | 287 | 98.3 | 97.2 |
| CONTACT | 285 | 100.0 | 100.0 |
| GOV_ID | 162 | 100.0 | 100.0 |
| NETWORK | 54 | 100.0 | 100.0 |
| DEMOGRAPHIC | 42 | 100.0 | 97.6 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| direct:name | 418 | 99.8 | 99.8 |
| indirect:date | 385 | 100.0 | 100.0 |
| indirect:postcode | 322 | 100.0 | 100.0 |
| indirect:city | 312 | 97.8 | 97.8 |
| indirect:company | 287 | 98.3 | 97.2 |
| indirect:state | 269 | 100.0 | 100.0 |
| direct:street_address | 233 | 100.0 | 100.0 |
| direct:account_number | 192 | 100.0 | 100.0 |
| direct:phone_number | 149 | 100.0 | 100.0 |
| direct:email | 136 | 100.0 | 100.0 |
| direct:bank_routing_number | 120 | 100.0 | 100.0 |
| direct:date_of_birth | 117 | 100.0 | 100.0 |
| direct:customer_id | 94 | 100.0 | 100.0 |
| direct:swift_bic | 90 | 97.8 | 97.8 |
| direct:iban | 89 | 100.0 | 100.0 |
| direct:first_name | 77 | 100.0 | 100.0 |
| direct:last_name | 77 | 100.0 | 100.0 |
| direct:tax_id | 66 | 100.0 | 100.0 |
| direct:ssn | 64 | 100.0 | 100.0 |
| direct:ipv4 | 54 | 100.0 | 100.0 |
| direct:employee_id | 50 | 100.0 | 94.0 |
| indirect:occupation | 42 | 100.0 | 97.6 |
| direct:credit_debit_card | 39 | 100.0 | 100.0 |
| direct:cvv | 39 | 46.2 | 46.2 |
| indirect:date_time | 29 | 100.0 | 100.0 |
| indirect:time | 27 | 100.0 | 100.0 |
| indirect:country | 15 | 100.0 | 100.0 |
| direct:driver_license_number | 13 | 100.0 | 100.0 |
| direct:passport_number | 6 | 100.0 | 100.0 |
| direct:health_plan_beneficiary_number | 5 | 100.0 | 100.0 |
| direct:vehicle_identifier | 4 | 100.0 | 100.0 |
| direct:license_plate | 4 | 100.0 | 100.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| csv_export | 940 | 97.8 | 97.8 |
| loan_application | 339 | 100.0 | 100.0 |
| bank_statement | 322 | 96.0 | 95.0 |
| invoice | 297 | 100.0 | 100.0 |
| kyc_form | 261 | 100.0 | 100.0 |
| nacha_ach | 260 | 100.0 | 98.8 |
| insurance_claim | 246 | 100.0 | 100.0 |
| swift_mt103 | 210 | 99.0 | 99.0 |
| contract | 208 | 100.0 | 99.5 |
| tax_w2 | 182 | 100.0 | 100.0 |
| tax_1099 | 169 | 100.0 | 100.0 |
| brokerage_statement | 154 | 100.0 | 100.0 |
| iso20022_xml | 140 | 100.0 | 100.0 |
| trade_confirmation | 96 | 100.0 | 100.0 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| csv_export | 20 | 614 | 96.6 | 96.7 | 100.0 | 88.1 | 16.762 |
| bank_statement | 16 | 82 | 98.8 | 98.7 | 95.0 | 53.3 | 24.507 |
| insurance_claim | 15 | 146 | 100.0 | 100.0 | 100.0 | 84.5 | 7.988 |
| invoice | 15 | 132 | 100.0 | 100.0 | 100.0 | 83.2 | 13.746 |
| kyc_form | 15 | 135 | 100.0 | 100.0 | 100.0 | 92.7 | 2.672 |
| loan_application | 15 | 159 | 100.0 | 100.0 | 100.0 | 86.5 | 7.209 |
| brokerage_statement | 14 | 98 | 100.0 | 100.0 | 100.0 | 37.7 | 35.586 |
| iso20022_xml | 14 | 91 | 100.0 | 100.0 | 100.0 | 75.4 | 6.674 |
| swift_mt103 | 14 | 140 | 98.6 | 98.6 | 100.0 | 76.4 | 8.413 |
| tax_1099 | 13 | 78 | 100.0 | 100.0 | 100.0 | 87.7 | 5.299 |
| tax_w2 | 13 | 91 | 100.0 | 100.0 | 100.0 | 57.0 | 18.215 |
| contract | 12 | 98 | 100.0 | 100.0 | 100.0 | 86.8 | 2.293 |
| nacha_ach | 12 | 224 | 100.0 | 100.0 | 100.0 | 46.6 | 7.176 |
| trade_confirmation | 12 | 48 | 100.0 | 100.0 | 100.0 | 61.2 | 15.848 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 47309 | 71.6 |
| ADDRESS | 16558 | 64.2 |
| tier:indirect | 15129 | 75.6 |
| FIN_ID | 11893 | 59.9 |
| ORG | 7939 | 69.6 |
| NAME | 7787 | 96.8 |
| CONTACT | 6592 | 90.0 |
| DATE | 5493 | 95.8 |
| GOV_ID | 1978 | 93.2 |
| SECRET | 1769 | 4.0 |
| DEMOGRAPHIC | 1697 | 38.4 |
| NETWORK | 732 | 100.0 |

## dev_work_hard (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| NAME | 2036 | 98.8 | 97.2 |
| DATE | 843 | 100.0 | 100.0 |
| CONTACT | 440 | 100.0 | 100.0 |
| ADDRESS | 261 | 100.0 | 100.0 |
| GOV_ID | 174 | 100.0 | 99.4 |
| DEMOGRAPHIC | 114 | 100.0 | 100.0 |
| ORG | 99 | 100.0 | 100.0 |
| FIN_ID | 75 | 100.0 | 100.0 |
| NETWORK | 58 | 100.0 | 100.0 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| direct:name | 952 | 97.9 | 95.6 |
| direct:first_name | 653 | 100.0 | 100.0 |
| direct:user_name | 431 | 98.8 | 96.3 |
| indirect:time | 349 | 100.0 | 100.0 |
| indirect:date | 331 | 100.0 | 100.0 |
| direct:email | 200 | 100.0 | 100.0 |
| direct:phone_number | 152 | 100.0 | 100.0 |
| indirect:date_time | 143 | 100.0 | 100.0 |
| indirect:occupation | 114 | 100.0 | 100.0 |
| indirect:company | 99 | 100.0 | 100.0 |
| direct:national_id | 92 | 100.0 | 100.0 |
| direct:url | 88 | 100.0 | 100.0 |
| direct:street_address | 83 | 100.0 | 100.0 |
| indirect:city | 83 | 100.0 | 100.0 |
| direct:ipv4 | 58 | 100.0 | 100.0 |
| indirect:postcode | 55 | 100.0 | 100.0 |
| direct:ssn | 47 | 100.0 | 97.9 |
| indirect:state | 40 | 100.0 | 100.0 |
| direct:tax_id | 35 | 100.0 | 100.0 |
| direct:employee_id | 20 | 100.0 | 100.0 |
| direct:date_of_birth | 20 | 100.0 | 100.0 |
| direct:bank_routing_number | 20 | 100.0 | 100.0 |
| direct:account_number | 20 | 100.0 | 100.0 |
| direct:credit_debit_card | 15 | 100.0 | 100.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| chat_log | 952 | 99.4 | 98.2 |
| email_thread | 915 | 99.9 | 99.8 |
| meeting_notes | 479 | 97.5 | 95.6 |
| it_ticket | 392 | 100.0 | 100.0 |
| hr_record | 360 | 100.0 | 100.0 |
| offer_letter | 340 | 99.1 | 98.8 |
| comp_table | 317 | 99.7 | 95.9 |
| expense_report | 180 | 100.0 | 100.0 |
| perf_review | 165 | 98.8 | 98.8 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| email_thread | 35 | 731 | 99.9 | 99.8 | 100.0 | 86.8 | 9.267 |
| chat_log | 30 | 610 | 99.0 | 99.5 | 100.0 | 77.9 | 14.248 |
| meeting_notes | 25 | 325 | 96.3 | 96.0 | 100.0 | 73.2 | 13.524 |
| comp_table | 20 | 218 | 99.5 | 99.5 | 100.0 | 84.1 | 9.684 |
| hr_record | 20 | 220 | 100.0 | 100.0 | 100.0 | 73.5 | 11.308 |
| it_ticket | 20 | 334 | 100.0 | 100.0 | 100.0 | 62.7 | 20.02 |
| offer_letter | 20 | 240 | 98.8 | 98.8 | 100.0 | 87.5 | 7.39 |
| expense_report | 15 | 90 | 100.0 | 100.0 | 100.0 | 73.8 | 14.881 |
| perf_review | 15 | 118 | 98.3 | 99.0 | 100.0 | 64.8 | 15.424 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 48825 | 83.3 |
| tier:indirect | 19781 | 64.9 |
| NAME | 19693 | 91.9 |
| CONTACT | 15679 | 94.6 |
| DATE | 8860 | 99.0 |
| DEMOGRAPHIC | 6297 | 33.3 |
| ADDRESS | 5027 | 72.0 |
| ORG | 4624 | 42.4 |
| SECRET | 2800 | 6.1 |
| FIN_ID | 2762 | 58.8 |
| GOV_ID | 2045 | 74.8 |
| NETWORK | 819 | 95.1 |

## dev_finance_hard (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| NAME | 1022 | 99.7 | 99.3 |
| DATE | 623 | 99.4 | 98.9 |
| ADDRESS | 470 | 100.0 | 99.6 |
| FIN_ID | 318 | 100.0 | 100.0 |
| CONTACT | 259 | 100.0 | 100.0 |
| ORG | 246 | 95.9 | 91.5 |
| GOV_ID | 177 | 100.0 | 100.0 |
| DEMOGRAPHIC | 25 | 100.0 | 100.0 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| direct:name | 655 | 99.5 | 98.9 |
| indirect:date | 467 | 99.1 | 98.5 |
| direct:first_name | 358 | 100.0 | 100.0 |
| indirect:company | 246 | 95.9 | 91.5 |
| direct:phone_number | 153 | 100.0 | 100.0 |
| direct:street_address | 145 | 100.0 | 98.6 |
| indirect:city | 136 | 100.0 | 100.0 |
| indirect:date_time | 131 | 100.0 | 100.0 |
| direct:account_number | 123 | 100.0 | 100.0 |
| indirect:postcode | 110 | 100.0 | 100.0 |
| direct:email | 106 | 100.0 | 100.0 |
| direct:iban | 84 | 100.0 | 100.0 |
| indirect:state | 65 | 100.0 | 100.0 |
| direct:tax_id | 64 | 100.0 | 100.0 |
| direct:swift_bic | 50 | 100.0 | 100.0 |
| direct:ssn | 48 | 100.0 | 100.0 |
| direct:bank_routing_number | 41 | 100.0 | 100.0 |
| indirect:occupation | 25 | 100.0 | 100.0 |
| direct:date_of_birth | 25 | 100.0 | 100.0 |
| direct:national_id | 25 | 100.0 | 100.0 |
| direct:customer_id | 20 | 100.0 | 100.0 |
| direct:license_plate | 20 | 100.0 | 100.0 |
| direct:vehicle_identifier | 20 | 100.0 | 100.0 |
| indirect:country | 14 | 100.0 | 100.0 |
| direct:last_name | 9 | 100.0 | 100.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| bank_statement | 589 | 98.0 | 95.4 |
| loan_application | 500 | 100.0 | 99.4 |
| client_chat | 448 | 100.0 | 100.0 |
| payment_message | 406 | 99.5 | 99.3 |
| kyc_form | 375 | 100.0 | 100.0 |
| insurance_claim | 280 | 99.6 | 99.6 |
| invoice | 260 | 99.2 | 98.8 |
| tax_w2 | 90 | 100.0 | 100.0 |
| swift_mt103 | 72 | 100.0 | 100.0 |
| iso20022_xml | 66 | 100.0 | 100.0 |
| tax_1099 | 54 | 100.0 | 100.0 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| payment_message | 30 | 316 | 99.4 | 99.3 | 100.0 | 76.4 | 12.103 |
| bank_statement | 25 | 205 | 100.0 | 100.0 | 96.9 | 52.5 | 36.899 |
| kyc_form | 25 | 286 | 100.0 | 100.0 | 100.0 | 71.3 | 20.469 |
| loan_application | 25 | 275 | 100.0 | 100.0 | 100.0 | 68.2 | 22.992 |
| client_chat | 20 | 282 | 100.0 | 100.0 | 100.0 | 86.7 | 7.032 |
| insurance_claim | 20 | 220 | 99.6 | 99.6 | 100.0 | 66.4 | 14.691 |
| invoice | 20 | 160 | 100.0 | 100.0 | 98.0 | 75.5 | 18.098 |
| iso20022_xml | 11 | 55 | 100.0 | 100.0 | 100.0 | 47.4 | 25.772 |
| swift_mt103 | 9 | 63 | 100.0 | 100.0 | 100.0 | 72.7 | 13.756 |
| tax_w2 | 9 | 54 | 100.0 | 100.0 | 100.0 | 65.1 | 38.214 |
| tax_1099 | 6 | 30 | 100.0 | 100.0 | 100.0 | 71.7 | 21.168 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 40298 | 68.8 |
| tier:indirect | 16629 | 69.0 |
| NAME | 11219 | 91.6 |
| ADDRESS | 10353 | 53.1 |
| FIN_ID | 7738 | 70.6 |
| CONTACT | 7492 | 74.5 |
| DATE | 6777 | 94.5 |
| ORG | 4990 | 89.6 |
| DEMOGRAPHIC | 4862 | 12.4 |
| GOV_ID | 1773 | 51.0 |
| SECRET | 1616 | 0.7 |
| NETWORK | 107 | 3.7 |

## dev_payments_struct (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| FIN_ID | 1276 | 100.0 | 99.8 |
| ADDRESS | 1125 | 99.6 | 99.6 |
| DATE | 727 | 100.0 | 99.7 |
| NAME | 651 | 98.6 | 98.5 |
| ORG | 512 | 99.6 | 99.2 |
| CONTACT | 227 | 100.0 | 100.0 |
| GOV_ID | 171 | 100.0 | 100.0 |
| DEMOGRAPHIC | 71 | 100.0 | 100.0 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| indirect:date | 521 | 100.0 | 100.0 |
| indirect:company | 512 | 99.6 | 99.2 |
| direct:name | 461 | 98.7 | 98.5 |
| indirect:city | 376 | 100.0 | 100.0 |
| direct:street_address | 371 | 100.0 | 100.0 |
| direct:swift_bic | 363 | 100.0 | 99.7 |
| direct:account_number | 317 | 100.0 | 99.4 |
| indirect:postcode | 263 | 99.6 | 99.6 |
| direct:bank_routing_number | 241 | 100.0 | 100.0 |
| direct:iban | 240 | 100.0 | 100.0 |
| direct:email | 142 | 100.0 | 100.0 |
| indirect:date_time | 122 | 100.0 | 98.4 |
| indirect:state | 115 | 96.5 | 96.5 |
| direct:employee_id | 106 | 100.0 | 100.0 |
| direct:ssn | 99 | 100.0 | 100.0 |
| direct:phone_number | 85 | 100.0 | 100.0 |
| direct:date_of_birth | 84 | 100.0 | 100.0 |
| direct:first_name | 83 | 100.0 | 100.0 |
| direct:last_name | 78 | 100.0 | 100.0 |
| indirect:occupation | 71 | 100.0 | 100.0 |
| direct:tax_id | 60 | 100.0 | 100.0 |
| direct:user_name | 29 | 89.7 | 89.7 |
| direct:national_id | 10 | 100.0 | 100.0 |
| direct:customer_id | 9 | 100.0 | 100.0 |
| direct:passport_number | 2 | 100.0 | 100.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| csv_payroll | 671 | 100.0 | 100.0 |
| iso20022_pain001 | 565 | 99.3 | 99.3 |
| iso20022_pacs008 | 359 | 100.0 | 100.0 |
| nacha_ach | 356 | 100.0 | 100.0 |
| iso20022_camt053 | 348 | 100.0 | 100.0 |
| swift_mt940 | 336 | 97.9 | 97.3 |
| swift_mt103 | 322 | 100.0 | 99.7 |
| csv_vendor_master | 280 | 100.0 | 100.0 |
| edifact_paymul | 240 | 100.0 | 100.0 |
| json_hr_record | 212 | 100.0 | 100.0 |
| iso20022_camt054 | 179 | 99.4 | 99.4 |
| json_bank_transactions | 178 | 100.0 | 100.0 |
| tax_1099 | 171 | 100.0 | 100.0 |
| tax_w2 | 163 | 100.0 | 99.4 |
| fix_execution_report | 152 | 98.7 | 98.7 |
| edifact_invoic | 146 | 99.3 | 99.3 |
| fix_allocation | 82 | 98.8 | 93.9 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| iso20022_pain001 | 18 | 322 | 100.0 | 100.0 | 98.4 | 62.7 | 6.348 |
| swift_mt103 | 18 | 222 | 100.0 | 100.0 | 100.0 | 67.4 | 12.58 |
| iso20022_pacs008 | 16 | 197 | 100.0 | 100.0 | 100.0 | 60.7 | 5.763 |
| iso20022_camt053 | 14 | 153 | 100.0 | 100.0 | 100.0 | 60.4 | 6.586 |
| nacha_ach | 14 | 265 | 100.0 | 100.0 | 100.0 | 48.0 | 14.746 |
| swift_mt940 | 14 | 181 | 96.7 | 96.7 | 99.4 | 46.2 | 37.769 |
| tax_1099 | 12 | 87 | 100.0 | 100.0 | 100.0 | 67.6 | 11.834 |
| tax_w2 | 12 | 79 | 100.0 | 100.0 | 100.0 | 56.9 | 25.276 |
| csv_payroll | 10 | 488 | 100.0 | 100.0 | 100.0 | 87.5 | 11.09 |
| fix_execution_report | 10 | 88 | 97.7 | 97.7 | 100.0 | 54.3 | 35.413 |
| iso20022_camt054 | 10 | 90 | 100.0 | 100.0 | 98.9 | 58.5 | 5.623 |
| json_bank_transactions | 10 | 83 | 100.0 | 100.0 | 100.0 | 67.0 | 12.252 |
| json_hr_record | 10 | 122 | 100.0 | 100.0 | 100.0 | 95.0 | 3.001 |
| csv_vendor_master | 8 | 175 | 100.0 | 100.0 | 100.0 | 92.2 | 8.22 |
| edifact_invoic | 8 | 59 | 100.0 | 100.0 | 98.9 | 57.9 | 28.164 |
| edifact_paymul | 8 | 111 | 100.0 | 100.0 | 100.0 | 71.5 | 26.496 |
| fix_allocation | 8 | 58 | 98.3 | 98.3 | 100.0 | 47.8 | 43.285 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 74704 | 61.0 |
| FIN_ID | 26896 | 52.2 |
| tier:indirect | 17235 | 81.1 |
| ADDRESS | 16218 | 66.3 |
| SECRET | 11090 | 22.2 |
| NAME | 10174 | 95.3 |
| CONTACT | 8326 | 81.5 |
| ORG | 7942 | 95.0 |
| DATE | 5405 | 95.8 |
| DEMOGRAPHIC | 3888 | 32.0 |
| GOV_ID | 1675 | 99.8 |
| NETWORK | 325 | 41.8 |

## Notes, caveats and negative results

**How to read the precision numbers.** Precision counts a redacted character as correct only if the dataset labels
it. Gretel labels no demographics at all and only some dates, places and organisations, so real quasi-identifiers
("Software Engineer", "New York", "December 31, 2021") count as errors there. On the dev split, DEMOGRAPHIC and
unlabelled DATE/ADDRESS findings are roughly half of all "false" characters. Nemotron labels these categories and
is the better guide to true precision.

**Manual audit of "false positives" (Gretel dev, 100 random findings that the labels do not cover, seed 7).**
Judged by hand: about 27 are real identifiers the dataset simply does not label (routing and policy numbers, IBAN
and BIC fragments, LEIs, e-mail addresses, transaction timestamps, ZIP codes, a person's occupation); about 8 are
debatable (governing-law jurisdictions, "Monday through Friday"); about 65 are genuine over-redaction. Of those 65,
roughly 30 are GLiNER `occupation`/demographic guesses on ordinary noun phrases ("Corporate Governance Guidelines",
"industry experts") and roughly 14 are GLiNER `password`/`api key` guesses ("transaction history", "prompts").
So about a third of the measured false positives are not errors, and two GLiNER labels cause most of the rest. This
is a small single-rater sample on a dev set: treat it as an indication, not a measurement.

**What did not work, or worked less than hoped**

* *Per-type confidence thresholds (B2).* Calibrated on the dev sets under the stated constraint (keep each type's
  recall at ≥ 99% of its value): about +1 point of precision. GLiNER's low-score findings are what carry recall for
  names and organisations on Gretel, so almost no threshold survives the recall constraint. Only two were kept.
* *"Unsupported finding" thresholds* (drop a GLiNER finding that no rule and no other model overlaps when its score
  is under a per-label threshold): about +3 points on every dev set with recall unchanged. The biggest offender,
  GLiNER's `occupation` label (9 true vs 550 false lone findings on the Nemotron dev sets), could NOT be thresholded
  without breaking the 99% constraint for DEMOGRAPHIC recall, so it stays.
* *Propagating only confident findings.* +1 point of precision, but it left other occurrences of a redacted value
  visible, i.e. it broke the zero-leak invariant (131 leak-check failures on the headline set). Reverted.
* *Precision targets (Gretel ≥ 55%, Nemotron ≥ 85%) are not met.* See the summary table. Reaching them with this
  ensemble would require giving up indirect recall (dropping demographics or unlabelled dates), which the ground
  rules forbid.
* *Raw-label direct recall ≥ 99% on Gretel is not met* (see table). On the dev split every remaining ≥50% miss was
  inspected: they are label noise ("Corporation" and "Complainant" labelled as names, "[Employee's Name]",
  "MM/DD/YYYY") plus one document with a bare 4-digit PIN in an MT940 line. Held-out misses were not inspected.

**Policy-adjusted labels.** `bench/gold_policy.py` now also excludes generic terms ("Borrower", "Company"), public
bodies and reporting periods ("Q3 2025"), reusing the lists the product ships, because the product deliberately does
not redact them. This makes the policy number a measure of "did we redact what we intend to redact". It cannot
validate the intent itself; the raw column next to it is there for that.

**Held-out hygiene.** Rules, word lists and thresholds were tuned only on the three dev sets and on the hand-built
regression set. `eval_gretel_fin_holdout` predates this work (the legacy part of the policy may have been informed
by it); `eval_fin_holdout2`, `eval_nemotron_fin_structured` and `eval_gretel_en` were built here and never opened.

**Latency columns** are measured inside 4 single-threaded worker processes running concurrently; the API uses
`MODEL_THREADS` intra-op threads per request instead, see `bench/out/load.md`.
