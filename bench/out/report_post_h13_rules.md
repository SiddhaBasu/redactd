# redactd benchmark report

Generated 2026-12-26 20:21 UTC · mode **rules** · shipped `redactd.pipeline.Pipeline` · 4 worker processes × 1 thread · total wall time 0.0 min

Recall = share of gold identifiers with ≥50% / ≥90% of their characters redacted. Precision = share of redacted characters that fall inside a gold span (Gretel leaves real PII unlabelled, so its precision understates reality). *Raw* uses dataset labels as-is; *policy* removes gold spans that are template placeholders and, for organisation labels only, generic phrases and public bodies (`bench/gold_policy.py`).

**Held-out** sets are never used to tune rules, thresholds or prompts. **Dev** sets are. The **regression** set (hand-built hard cases) was written by us and rules were fixed against it, so it shows that known hard cases pass, not how unseen text behaves.

## Summary

| Set | Role | Docs | Direct ≥50 raw | Direct ≥90 raw | Indirect ≥50 raw | Indirect ≥90 raw | Prec raw | Direct ≥50 pol | Direct ≥90 pol | Indirect ≥50 pol | Indirect ≥90 pol | Prec pol |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| eval_gretel_fin | dev | 200 | 44.8 | 44.1 | 71.7 | 66.8 | 63.5 | 44.2 | 43.8 | 77.9 | 72.8 | 61.9 |
| eval_nemotron_fin | dev | 300 | 52.8 | 50.9 | 47.5 | 46.4 | 97.2 | 52.8 | 50.9 | 48.0 | 46.9 | 97.2 |
| dev_nemotron_fin_structured | dev | 200 | 50.8 | 48.9 | 58.4 | 54.0 | 88.9 | 50.8 | 48.9 | 61.9 | 57.2 | 88.9 |
| dev_nemotron_med | dev | 200 | 42.4 | 40.9 | 28.7 | 27.7 | 93.6 | 42.4 | 40.9 | 29.3 | 28.3 | 93.6 |
| dev_work | dev | 200 | 25.0 | 25.0 | 59.4 | 53.7 | 98.5 | 25.0 | 25.0 | 59.6 | 53.9 | 98.5 |
| dev_finance_v2 | dev | 200 | 60.9 | 60.5 | 60.4 | 59.0 | 90.7 | 60.9 | 60.5 | 60.4 | 59.0 | 90.7 |
| dev_work_hard | dev | 200 | 24.5 | 24.5 | 75.9 | 75.3 | 96.5 | 24.5 | 24.5 | 75.9 | 75.3 | 96.5 |
| dev_finance_hard | dev | 200 | 38.9 | 38.2 | 43.4 | 42.5 | 89.9 | 38.9 | 38.2 | 43.4 | 42.5 | 89.9 |
| dev_payments_struct | dev | 200 | 68.3 | 67.8 | 64.5 | 64.3 | 90.5 | 68.3 | 67.8 | 64.5 | 64.3 | 90.5 |

## Leak regression (A3)

`leak_check` must be empty for every rendered document. *Gold direct values in output* is a raw string search of the redacted output for every gold DIRECT value; it counts every miss and also short values that survive as substrings of unrelated words.

| Set | leak_check failures | Gold direct values still in output | of | Docs affected |
|---|---:|---:|---:|---:|
| eval_gretel_fin | 0 | 243 | 513 | 153 / 200 |
| eval_nemotron_fin | 0 | 539 | 1270 | 244 / 300 |
| dev_nemotron_fin_structured | 0 | 357 | 824 | 163 / 200 |
| dev_nemotron_med | 0 | 425 | 863 | 191 / 200 |
| dev_work | 0 | 1222 | 1722 | 200 / 200 |
| dev_finance_v2 | 0 | 809 | 2106 | 184 / 200 |
| dev_work_hard | 0 | 1703 | 2373 | 200 / 200 |
| dev_finance_hard | 0 | 1064 | 1828 | 191 / 200 |
| dev_payments_struct | 0 | 881 | 2730 | 155 / 200 |

## Entity-level and span metrics (`bench/score.py`, raw labels)

All-mentions recall: gold mentions grouped by exact string within a document; an entity counts only if every mention is ≥50% redacted (TAB-style, lower bound). Doc-direct: share of documents with every direct identifier caught.

| Set | Direct all-mentions | Indirect all-mentions | Doc-direct | Span P | FP / 1k chars | Type acc |
|---|---:|---:|---:|---:|---:|---:|
| eval_gretel_fin | 49.5 | 71.0 | 8.6 | 59.9 | 1.326 | 97.0 |
| eval_nemotron_fin | 56.4 | 47.3 | 18.3 | 98.1 | 0.108 | 94.3 |
| dev_nemotron_fin_structured | 55.3 | 54.3 | 17.5 | 91.4 | 0.412 | 91.5 |
| dev_nemotron_med | 49.9 | 28.4 | 4.0 | 95.9 | 0.188 | 90.7 |
| dev_work | 29.0 | 62.2 | 0.0 | 97.6 | 0.278 | 98.1 |
| dev_finance_v2 | 61.8 | 61.3 | 8.0 | 90.9 | 1.386 | 97.8 |
| dev_work_hard | 27.8 | 76.7 | 0.0 | 95.5 | 0.553 | 99.5 |
| dev_finance_hard | 41.1 | 44.9 | 4.5 | 87.9 | 1.637 | 95.0 |
| dev_payments_struct | 68.0 | 63.9 | 22.5 | 90.5 | 1.056 | 91.5 |

## Latency (per document, measured inside the worker; all workers busy)

| Set | mean chars | p50 ms | p95 ms | p99 ms | ms / 1k chars | stage share |
|---|---:|---:|---:|---:|---:|---|
| eval_gretel_fin | 1481 | 3 | 5 | 6 | 2 | rules 73%, finalize 27% |
| eval_nemotron_fin | 615 | 1 | 2 | 3 | 2 | rules 72%, finalize 28% |
| dev_nemotron_fin_structured | 1031 | 2 | 5 | 8 | 2 | rules 68%, finalize 32% |
| dev_nemotron_med | 665 | 1 | 4 | 7 | 2 | rules 68%, finalize 32% |
| dev_work | 809 | 2 | 3 | 6 | 2 | rules 69%, finalize 31% |
| dev_finance_v2 | 688 | 2 | 3 | 4 | 3 | rules 61%, finalize 38% |
| dev_work_hard | 705 | 2 | 3 | 5 | 2 | rules 72%, finalize 28% |
| dev_finance_hard | 558 | 2 | 3 | 3 | 3 | rules 69%, finalize 31% |
| dev_payments_struct | 1472 | 3 | 18 | 22 | 4 | rules 46%, finalize 54% |

## eval_gretel_fin (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| NAME | 304 | 4.3 | 3.6 |
| ORG | 284 | 66.9 | 63.0 |
| ADDRESS | 200 | 81.0 | 80.5 |
| DATE | 94 | 88.3 | 80.9 |
| CONTACT | 69 | 98.6 | 95.7 |
| FIN_ID | 65 | 41.5 | 41.5 |
| GOV_ID | 19 | 73.7 | 73.7 |
| NETWORK | 11 | 100.0 | 100.0 |
| SECRET | 11 | 36.4 | 36.4 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| indirect:company | 284 | 66.9 | 63.0 |
| direct:name | 271 | 4.8 | 4.1 |
| direct:street_address | 191 | 80.1 | 79.6 |
| indirect:date | 68 | 88.2 | 85.3 |
| direct:email | 36 | 100.0 | 100.0 |
| direct:phone_number | 33 | 97.0 | 90.9 |
| direct:first_name | 31 | 0.0 | 0.0 |
| indirect:time | 13 | 84.6 | 53.8 |
| direct:account_pin | 12 | 41.7 | 41.7 |
| direct:date_of_birth | 11 | 90.9 | 90.9 |
| direct:credit_card_security_code | 10 | 0.0 | 0.0 |
| direct:employee_id | 10 | 0.0 | 0.0 |
| direct:local_latlng | 9 | 100.0 | 100.0 |
| direct:customer_id | 9 | 44.4 | 44.4 |
| direct:ssn | 8 | 100.0 | 100.0 |
| direct:passport_number | 8 | 62.5 | 62.5 |
| direct:credit_card_number | 7 | 57.1 | 57.1 |
| direct:ipv4 | 7 | 100.0 | 100.0 |
| direct:password | 7 | 28.6 | 28.6 |
| direct:swift_bic_code | 6 | 100.0 | 100.0 |
| direct:iban | 6 | 100.0 | 100.0 |
| direct:ipv6 | 4 | 100.0 | 100.0 |
| direct:api_key | 4 | 50.0 | 50.0 |
| direct:bank_routing_number | 3 | 33.3 | 33.3 |
| direct:driver_license_number | 3 | 33.3 | 33.3 |
| indirect:date_time | 2 | 100.0 | 50.0 |
| direct:bban | 2 | 50.0 | 50.0 |
| direct:last_name | 1 | 0.0 | 0.0 |
| direct:user_name | 1 | 0.0 | 0.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| Loan Application | 101 | 71.3 | 70.3 |
| BAI Format | 50 | 60.0 | 56.0 |
| SWIFT Message | 47 | 76.6 | 76.6 |
| Policyholder's Report | 43 | 62.8 | 53.5 |
| IT support ticket | 39 | 33.3 | 33.3 |
| Customer support conversational log | 37 | 29.7 | 29.7 |
| Customer Agreement | 35 | 28.6 | 20.0 |
| Payment Confirmation | 31 | 61.3 | 58.1 |
| Audit Report | 31 | 83.9 | 83.9 |
| EDI | 31 | 41.9 | 41.9 |
| Supply Chain Management Agreement | 29 | 51.7 | 51.7 |
| FIX Protocol | 29 | 44.8 | 44.8 |
| Bill of Lading | 29 | 55.2 | 51.7 |
| Financial Risk Assessment | 25 | 96.0 | 96.0 |
| Regulatory Compliance Guide | 25 | 20.0 | 20.0 |
| Insurance Policy | 24 | 58.3 | 54.2 |
| Trade Confirmation | 23 | 78.3 | 73.9 |
| CSV | 21 | 33.3 | 33.3 |
| Financial Disclosure Statement | 21 | 9.5 | 9.5 |
| Compliance Certificate | 21 | 71.4 | 71.4 |
| MT940 | 17 | 29.4 | 29.4 |
| Employment Contract | 17 | 47.1 | 47.1 |
| Credit Card Statement | 16 | 43.8 | 43.8 |
| Email | 16 | 18.8 | 18.8 |
| Health Insurance Claim Form | 16 | 68.8 | 56.2 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| Loan Application | 16 | 77 | 66.2 | 72.3 | 87.5 | 77.3 | 1.343 |
| BAI Format | 10 | 30 | 33.3 | 33.3 | 100.0 | 53.4 | 5.926 |
| IT support ticket | 10 | 31 | 25.8 | 40.0 | 62.5 | 51.1 | 1.028 |
| FIX Protocol | 8 | 24 | 54.2 | 52.6 | 0.0 | 59.2 | 3.739 |
| EDI | 7 | 24 | 33.3 | 33.3 | 71.4 | 52.6 | 3.39 |
| Policyholder's Report | 7 | 36 | 63.9 | 61.3 | 57.1 | 72.8 | 0.821 |
| SWIFT Message | 7 | 33 | 72.7 | 66.7 | 85.7 | 62.2 | 6.78 |
| Customer support conversational log | 6 | 35 | 28.6 | 35.7 | 50.0 | 29.7 | 2.229 |
| Audit Report | 5 | 4 | 25.0 | 25.0 | 92.6 | 83.3 | 0.095 |
| CSV | 5 | 21 | 33.3 | 33.3 | – | 52.2 | 3.462 |
| Payment Confirmation | 5 | 21 | 42.9 | 47.1 | 100.0 | 65.7 | 1.749 |
| Annual Report | 4 | 4 | 50.0 | 50.0 | 66.7 | 94.9 | 0.0 |
| Bill of Lading | 4 | 16 | 50.0 | 50.0 | 61.5 | 65.4 | 2.102 |
| Customer Agreement | 4 | 22 | 27.3 | 50.0 | 30.8 | 86.4 | 0.36 |
| Dispute Resolution Policy | 4 | 11 | 0.0 | 0.0 | 100.0 | 48.5 | 0.222 |
| Employment Contract | 4 | 14 | 42.9 | 50.0 | 66.7 | 87.9 | 0.375 |
| FpML | 4 | 7 | 14.3 | 14.3 | 50.0 | 39.4 | 1.424 |
| Insurance Policy | 4 | 11 | 36.4 | 33.3 | 76.9 | 75.2 | 1.205 |
| Investment Prospectus | 4 | 5 | 40.0 | 50.0 | 100.0 | 69.6 | 0.408 |
| Privacy Policy | 4 | 12 | 41.7 | 41.7 | – | 40.2 | 0.672 |
| Regulatory Compliance Guide | 4 | 9 | 55.6 | 57.1 | 0.0 | 99.1 | 0.0 |
| Safety Data Sheet | 4 | 8 | 75.0 | 75.0 | 50.0 | 65.0 | 1.176 |
| Supply Chain Management Agreement | 4 | 15 | 33.3 | 40.0 | 71.4 | 69.2 | 0.361 |
| Compliance Certificate | 3 | 10 | 40.0 | 33.3 | 100.0 | 90.9 | 0.664 |
| Corporate Governance Guidelines | 3 | 6 | 50.0 | 50.0 | 100.0 | 99.2 | 0.0 |
| Email | 3 | 11 | 18.2 | 28.6 | 20.0 | 30.4 | 0.735 |
| Financial Regulatory Compliance Report | 3 | 12 | 41.7 | 40.0 | – | 100.0 | 0.0 |
| Financial Risk Assessment | 3 | 1 | 0.0 | 0.0 | 100.0 | 100.0 | 0.0 |
| Financial Statement | 3 | 4 | 75.0 | 75.0 | 100.0 | 43.3 | 2.223 |
| Real Estate Loan Agreement | 3 | 11 | 54.5 | 55.6 | 33.3 | 77.7 | 0.365 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 10111 | 65.9 |
| tier:indirect | 7307 | 56.2 |
| ADDRESS | 5055 | 91.9 |
| ORG | 4546 | 68.6 |
| CONTACT | 2806 | 39.0 |
| DATE | 2761 | 35.8 |
| FIN_ID | 918 | 34.2 |
| SECRET | 769 | 17.7 |
| NETWORK | 293 | 78.8 |
| GOV_ID | 160 | 92.5 |
| NAME | 110 | 87.3 |

## eval_nemotron_fin (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| FIN_ID | 480 | 59.4 | 58.5 |
| NAME | 370 | 1.6 | 1.6 |
| ADDRESS | 265 | 46.0 | 41.9 |
| CONTACT | 262 | 95.8 | 95.8 |
| DATE | 221 | 91.9 | 91.0 |
| DEMOGRAPHIC | 141 | 0.0 | 0.0 |
| ORG | 127 | 55.1 | 51.2 |
| GOV_ID | 103 | 60.2 | 50.5 |
| NETWORK | 49 | 98.0 | 98.0 |
| SECRET | 34 | 23.5 | 17.6 |
| HEALTH | 17 | 17.6 | 17.6 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| direct:first_name | 194 | 0.5 | 0.5 |
| direct:account_number | 167 | 79.6 | 78.4 |
| direct:last_name | 144 | 3.5 | 3.5 |
| indirect:date | 137 | 91.2 | 90.5 |
| indirect:company_name | 127 | 55.1 | 51.2 |
| direct:email | 121 | 99.2 | 99.2 |
| direct:customer_id | 106 | 73.6 | 72.6 |
| direct:url | 81 | 93.8 | 93.8 |
| direct:street_address | 71 | 60.6 | 45.1 |
| indirect:country | 67 | 11.9 | 11.9 |
| direct:credit_debit_card | 64 | 12.5 | 10.9 |
| direct:bank_routing_number | 61 | 70.5 | 70.5 |
| indirect:state | 45 | 42.2 | 42.2 |
| direct:phone_number | 43 | 90.7 | 90.7 |
| indirect:city | 35 | 57.1 | 57.1 |
| direct:date_of_birth | 35 | 100.0 | 100.0 |
| indirect:occupation | 33 | 0.0 | 0.0 |
| direct:user_name | 32 | 0.0 | 0.0 |
| indirect:time | 31 | 80.6 | 77.4 |
| indirect:employment_status | 31 | 0.0 | 0.0 |
| direct:swift_bic | 29 | 62.1 | 62.1 |
| indirect:postcode | 28 | 75.0 | 75.0 |
| direct:ipv4 | 26 | 100.0 | 100.0 |
| direct:biometric_identifier | 26 | 38.5 | 0.0 |
| direct:ssn | 25 | 100.0 | 100.0 |
| direct:cvv | 23 | 4.3 | 4.3 |
| indirect:race_ethnicity | 20 | 0.0 | 0.0 |
| direct:health_plan_beneficiary_number | 19 | 68.4 | 68.4 |
| indirect:date_time | 18 | 100.0 | 100.0 |
| direct:http_cookie | 17 | 11.8 | 0.0 |
| direct:pin | 17 | 0.0 | 0.0 |
| indirect:blood_type | 17 | 17.6 | 17.6 |
| direct:fax_number | 17 | 94.1 | 94.1 |
| indirect:education_level | 14 | 0.0 | 0.0 |
| direct:tax_id | 14 | 64.3 | 64.3 |
| direct:password | 12 | 8.3 | 8.3 |
| indirect:county | 11 | 27.3 | 27.3 |
| direct:mac_address | 10 | 100.0 | 100.0 |
| direct:ipv6 | 10 | 90.0 | 90.0 |
| indirect:religious_belief | 10 | 0.0 | 0.0 |
| direct:employee_id | 9 | 0.0 | 0.0 |
| indirect:age | 8 | 0.0 | 0.0 |
| indirect:language | 8 | 0.0 | 0.0 |
| direct:coordinate | 8 | 100.0 | 100.0 |
| direct:medical_record_number | 8 | 50.0 | 50.0 |
| indirect:sexuality | 8 | 0.0 | 0.0 |
| indirect:political_view | 7 | 0.0 | 0.0 |
| direct:certificate_license_number | 7 | 14.3 | 14.3 |
| direct:api_key | 5 | 100.0 | 100.0 |
| direct:unique_id | 4 | 100.0 | 100.0 |
| direct:device_identifier | 3 | 100.0 | 100.0 |
| indirect:gender | 2 | 0.0 | 0.0 |
| direct:vehicle_identifier | 2 | 0.0 | 0.0 |
| direct:license_plate | 2 | 0.0 | 0.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| Title Deed | 58 | 53.4 | 53.4 |
| Investment Strategy | 35 | 68.6 | 68.6 |
| transfusion compatibility chart | 28 | 35.7 | 35.7 |
| Client Banking Information Sheet | 27 | 40.7 | 40.7 |
| Affidavit of No Encumbrance | 26 | 46.2 | 42.3 |
| Tax Documentation | 25 | 36.0 | 36.0 |
| Home Inspection Report | 24 | 50.0 | 50.0 |
| Fund Prospectus | 24 | 66.7 | 66.7 |
| Premium Invoice | 24 | 66.7 | 66.7 |
| Business Contact Information Sheet | 23 | 47.8 | 47.8 |
| Network Configuration File | 23 | 60.9 | 60.9 |
| Investment Roadmap | 22 | 77.3 | 77.3 |
| Risk Management Plan | 22 | 72.7 | 68.2 |
| Tax Information Form | 20 | 55.0 | 55.0 |
| Investment Memorandum | 20 | 40.0 | 40.0 |
| Power of Attorney | 19 | 36.8 | 31.6 |
| Bank Account Opening | 18 | 27.8 | 27.8 |
| Legal Correspondence Cover Page | 18 | 22.2 | 22.2 |
| Loan Application | 18 | 38.9 | 38.9 |
| Tax Exemption Form | 17 | 29.4 | 23.5 |
| Loan Agreement | 17 | 41.2 | 35.3 |
| Financial Solutions | 17 | 52.9 | 52.9 |
| Debit Card Policy | 17 | 41.2 | 41.2 |
| Policy Renewal Form | 17 | 41.2 | 41.2 |
| School Registration Form | 17 | 35.3 | 35.3 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| Investment Strategy | 6 | 16 | 87.5 | 87.5 | 52.6 | 99.8 | 0.0 |
| Client Banking Information Sheet | 5 | 24 | 45.8 | 45.8 | 0.0 | 95.4 | 0.275 |
| Network Configuration File | 5 | 22 | 63.6 | 66.7 | 0.0 | 99.7 | 0.0 |
| Tax Information Form | 4 | 16 | 62.5 | 66.7 | 25.0 | 99.1 | 0.0 |
| Title Deed | 4 | 30 | 36.7 | 50.0 | 71.4 | 89.4 | 0.0 |
| Bank Account Setup Form | 3 | 14 | 42.9 | 46.2 | 0.0 | 100.0 | 0.0 |
| Business Contact Information Sheet | 3 | 15 | 66.7 | 66.7 | 12.5 | 99.4 | 0.0 |
| Financial Solutions | 3 | 13 | 61.5 | 61.5 | 25.0 | 99.3 | 0.0 |
| Fund Prospectus | 3 | 14 | 71.4 | 71.4 | 60.0 | 94.7 | 0.0 |
| Funding Request | 3 | 12 | 66.7 | 72.7 | 25.0 | 100.0 | 0.0 |
| Home Inspection Report | 3 | 17 | 52.9 | 60.0 | 42.9 | 99.2 | 0.0 |
| Investment Roadmap | 3 | 13 | 100.0 | 100.0 | 44.4 | 99.2 | 0.0 |
| Premium Invoice | 3 | 17 | 52.9 | 53.8 | 100.0 | 90.7 | 0.427 |
| Risk Management Plan | 3 | 12 | 83.3 | 83.3 | 60.0 | 99.7 | 0.0 |
| Router DHCP Lease Log | 3 | 7 | 100.0 | 100.0 | 100.0 | 100.0 | 0.0 |
| Tax Documentation | 3 | 20 | 35.0 | 38.9 | 40.0 | 100.0 | 0.0 |
| Tax Form | 3 | 8 | 50.0 | 50.0 | 100.0 | 100.0 | 0.0 |
| Account Statement | 2 | 7 | 71.4 | 71.4 | 75.0 | 99.4 | 0.0 |
| Affidavit of No Encumbrance | 2 | 10 | 40.0 | 42.9 | 50.0 | 89.8 | 0.0 |
| Analytics Configuration File | 2 | 7 | 57.1 | 57.1 | – | 99.2 | 0.0 |
| Annual Report | 2 | 6 | 66.7 | 66.7 | 100.0 | 100.0 | 0.0 |
| Bank Account Opening | 2 | 12 | 33.3 | 33.3 | 16.7 | 78.9 | 1.221 |
| Browser Session Report | 2 | 10 | 60.0 | 60.0 | 100.0 | 100.0 | 0.0 |
| Catastrophe Plan | 2 | 6 | 100.0 | 100.0 | 28.6 | 95.2 | 0.464 |
| Client Advisory Note | 2 | 11 | 45.5 | 45.5 | 80.0 | 100.0 | 0.0 |
| Client Profile | 2 | 13 | 61.5 | 60.0 | 0.0 | 100.0 | 0.0 |
| Credit Authorization | 2 | 15 | 33.3 | 45.5 | 0.0 | 100.0 | 0.0 |
| Credit Card Disclosure | 2 | 10 | 40.0 | 40.0 | – | 99.1 | 0.0 |
| Credit Policy Document | 2 | 5 | 40.0 | 40.0 | 14.3 | 98.9 | 0.0 |
| Credit Score | 2 | 8 | 37.5 | 42.9 | 0.0 | 100.0 | 0.0 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 15121 | 98.2 |
| CONTACT | 8702 | 99.2 |
| tier:indirect | 4018 | 93.6 |
| FIN_ID | 2702 | 99.3 |
| DATE | 2255 | 99.9 |
| ORG | 1757 | 85.4 |
| ADDRESS | 1509 | 90.3 |
| NETWORK | 867 | 100.0 |
| SECRET | 703 | 99.9 |
| GOV_ID | 594 | 94.4 |
| NAME | 44 | 90.9 |
| HEALTH | 6 | 100.0 |

## dev_nemotron_fin_structured (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| FIN_ID | 378 | 60.1 | 59.0 |
| NAME | 310 | 0.0 | 0.0 |
| DATE | 274 | 89.8 | 86.1 |
| ADDRESS | 189 | 36.5 | 34.9 |
| CONTACT | 171 | 97.1 | 97.1 |
| ORG | 135 | 75.6 | 63.7 |
| GOV_ID | 98 | 67.3 | 55.1 |
| DEMOGRAPHIC | 84 | 1.2 | 0.0 |
| SECRET | 25 | 32.0 | 28.0 |
| NETWORK | 19 | 94.7 | 94.7 |
| HEALTH | 14 | 35.7 | 35.7 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| indirect:date | 193 | 89.1 | 86.0 |
| direct:first_name | 164 | 0.0 | 0.0 |
| indirect:company_name | 135 | 75.6 | 63.7 |
| direct:last_name | 124 | 0.0 | 0.0 |
| direct:account_number | 121 | 75.2 | 74.4 |
| direct:customer_id | 86 | 67.4 | 66.3 |
| direct:email | 82 | 100.0 | 100.0 |
| direct:street_address | 59 | 62.7 | 57.6 |
| direct:credit_debit_card | 56 | 16.1 | 12.5 |
| direct:url | 50 | 94.0 | 94.0 |
| direct:bank_routing_number | 46 | 71.7 | 71.7 |
| indirect:country | 35 | 8.6 | 8.6 |
| direct:phone_number | 31 | 93.5 | 93.5 |
| direct:date_of_birth | 30 | 100.0 | 100.0 |
| indirect:occupation | 29 | 3.4 | 0.0 |
| indirect:time | 28 | 78.6 | 64.3 |
| indirect:state | 28 | 21.4 | 21.4 |
| direct:ssn | 27 | 100.0 | 100.0 |
| direct:cvv | 27 | 55.6 | 55.6 |
| direct:biometric_identifier | 25 | 48.0 | 0.0 |
| indirect:city | 23 | 21.7 | 21.7 |
| indirect:date_time | 23 | 95.7 | 95.7 |
| indirect:county | 22 | 4.5 | 4.5 |
| direct:user_name | 22 | 0.0 | 0.0 |
| indirect:postcode | 19 | 73.7 | 73.7 |
| direct:pin | 16 | 68.8 | 68.8 |
| indirect:employment_status | 15 | 0.0 | 0.0 |
| direct:medical_record_number | 15 | 93.3 | 93.3 |
| indirect:blood_type | 14 | 35.7 | 35.7 |
| direct:swift_bic | 13 | 61.5 | 61.5 |
| direct:password | 12 | 33.3 | 33.3 |
| indirect:race_ethnicity | 11 | 0.0 | 0.0 |
| direct:ipv4 | 10 | 100.0 | 100.0 |
| direct:http_cookie | 9 | 11.1 | 0.0 |
| direct:health_plan_beneficiary_number | 8 | 37.5 | 37.5 |
| direct:employee_id | 8 | 0.0 | 0.0 |
| direct:fax_number | 8 | 100.0 | 100.0 |
| indirect:language | 8 | 0.0 | 0.0 |
| direct:tax_id | 8 | 87.5 | 87.5 |
| indirect:religious_belief | 6 | 0.0 | 0.0 |
| direct:certificate_license_number | 6 | 16.7 | 16.7 |
| direct:national_id | 6 | 33.3 | 33.3 |
| direct:ipv6 | 5 | 100.0 | 100.0 |
| direct:unique_id | 5 | 40.0 | 40.0 |
| indirect:age | 5 | 0.0 | 0.0 |
| indirect:gender | 4 | 0.0 | 0.0 |
| direct:api_key | 4 | 75.0 | 75.0 |
| direct:coordinate | 3 | 100.0 | 100.0 |
| indirect:education_level | 3 | 0.0 | 0.0 |
| indirect:political_view | 3 | 0.0 | 0.0 |
| direct:device_identifier | 2 | 50.0 | 50.0 |
| direct:mac_address | 2 | 100.0 | 100.0 |
| direct:vehicle_identifier | 2 | 0.0 | 0.0 |
| direct:license_plate | 1 | 0.0 | 0.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| Risk Assessment | 33 | 66.7 | 60.6 |
| Affidavit of No Unpaid Assessments | 32 | 46.9 | 46.9 |
| Investment Strategy | 29 | 65.5 | 51.7 |
| Credit Policy Document | 27 | 70.4 | 70.4 |
| Trade Authorization | 26 | 38.5 | 38.5 |
| Medical Records Release Form | 25 | 60.0 | 60.0 |
| Investment Policy Statement | 24 | 41.7 | 37.5 |
| Investment Objectives | 22 | 54.5 | 50.0 |
| Market Analysis Report | 22 | 77.3 | 40.9 |
| Insurance Endorsement | 22 | 63.6 | 63.6 |
| Investment Forecast | 22 | 81.8 | 77.3 |
| Investment Review | 22 | 50.0 | 50.0 |
| System Diagnostic Log | 22 | 63.6 | 54.5 |
| blood bank inventory record | 21 | 57.1 | 57.1 |
| Account Closing Form | 21 | 61.9 | 61.9 |
| Quitclaim Deed | 20 | 45.0 | 45.0 |
| Incident Report | 20 | 45.0 | 45.0 |
| Investment Proposal | 20 | 85.0 | 80.0 |
| Insurance Compliance Report | 19 | 73.7 | 63.2 |
| Driver License | 19 | 42.1 | 42.1 |
| Debt Settlement Plan | 19 | 63.2 | 63.2 |
| Affidavit of No Unpaid Liabilities | 19 | 15.8 | 15.8 |
| Reinsurance Agreement | 19 | 84.2 | 84.2 |
| Affidavit of Title | 18 | 16.7 | 16.7 |
| clinical trial participant biometric file | 17 | 58.8 | 58.8 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| Risk Assessment | 4 | 18 | 77.8 | 76.5 | 53.3 | 99.8 | 0.0 |
| Disability Claim | 3 | 15 | 46.7 | 50.0 | 0.0 | 100.0 | 0.0 |
| Insurance Endorsement | 3 | 7 | 71.4 | 66.7 | 60.0 | 100.0 | 0.0 |
| Investment Objectives | 3 | 16 | 50.0 | 50.0 | 66.7 | 76.5 | 1.104 |
| Investment Strategy | 3 | 16 | 75.0 | 75.0 | 53.8 | 99.4 | 0.0 |
| Medical Records Release Form | 3 | 24 | 58.3 | 63.6 | 100.0 | 96.7 | 0.0 |
| API biometric identifier payload | 2 | 11 | 36.4 | 36.4 | 100.0 | 100.0 | 0.0 |
| Account Closing Form | 2 | 17 | 52.9 | 63.6 | 100.0 | 100.0 | 0.0 |
| Account Statement | 2 | 7 | 0.0 | 0.0 | 100.0 | 96.9 | 0.0 |
| Bank Account Closure | 2 | 13 | 30.8 | 37.5 | 100.0 | 96.4 | 0.0 |
| Client Advisory Report | 2 | 11 | 81.8 | 71.4 | 0.0 | 98.1 | 0.0 |
| Client Communication Log | 2 | 5 | 60.0 | 60.0 | 40.0 | 100.0 | 0.0 |
| Cookie Consent Record | 2 | 8 | 62.5 | 62.5 | 100.0 | 47.6 | 2.868 |
| Credit Policy Document | 2 | 25 | 76.0 | 75.0 | 0.0 | 100.0 | 0.0 |
| Debit Card Cancellation Form | 2 | 10 | 50.0 | 50.0 | 100.0 | 85.9 | 0.986 |
| Debt Settlement Plan | 2 | 15 | 66.7 | 72.7 | 50.0 | 97.0 | 0.512 |
| Driver License | 2 | 16 | 37.5 | 33.3 | 66.7 | 100.0 | 0.0 |
| Financial Statement | 2 | 4 | 75.0 | 75.0 | 33.3 | 56.5 | 2.189 |
| Incident Report | 2 | 15 | 40.0 | 50.0 | 60.0 | 98.5 | 0.0 |
| Insurance Claim Form | 2 | 6 | 66.7 | 66.7 | 100.0 | 100.0 | 0.0 |
| Insurance Claim Summary | 2 | 6 | 16.7 | 20.0 | 50.0 | 90.9 | 0.0 |
| Insurance Compliance Report | 2 | 9 | 77.8 | 77.8 | 70.0 | 99.7 | 0.0 |
| Investment Forecast | 2 | 7 | 85.7 | 83.3 | 80.0 | 92.0 | 0.281 |
| Investment Policy Statement | 2 | 18 | 33.3 | 60.0 | 66.7 | 67.1 | 1.061 |
| Investment Proposal | 2 | 13 | 76.9 | 76.9 | 100.0 | 85.9 | 0.655 |
| Investment Review | 2 | 14 | 35.7 | 33.3 | 75.0 | 71.3 | 1.251 |
| Manual Payment Request | 2 | 9 | 44.4 | 50.0 | 75.0 | 88.6 | 1.038 |
| Market Analysis | 2 | 7 | 85.7 | 85.7 | 62.5 | 98.8 | 0.0 |
| Market Analysis Report | 2 | 6 | 100.0 | 100.0 | 68.8 | 100.0 | 0.0 |
| Quitclaim Deed | 2 | 14 | 35.7 | 50.0 | 66.7 | 92.7 | 0.0 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 10523 | 95.9 |
| tier:indirect | 6440 | 77.5 |
| CONTACT | 5867 | 97.3 |
| ORG | 3654 | 61.8 |
| DATE | 2776 | 98.0 |
| FIN_ID | 2113 | 97.5 |
| ADDRESS | 990 | 95.2 |
| SECRET | 646 | 72.8 |
| GOV_ID | 557 | 100.0 |
| NETWORK | 350 | 100.0 |
| HEALTH | 10 | 100.0 |

## dev_nemotron_med (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| NAME | 488 | 10.2 | 10.2 |
| GOV_ID | 303 | 56.4 | 51.5 |
| DEMOGRAPHIC | 224 | 1.3 | 0.4 |
| DATE | 220 | 95.0 | 94.1 |
| CONTACT | 102 | 100.0 | 100.0 |
| ADDRESS | 77 | 29.9 | 26.0 |
| FIN_ID | 56 | 26.8 | 26.8 |
| HEALTH | 55 | 34.5 | 34.5 |
| ORG | 41 | 17.1 | 17.1 |
| SECRET | 8 | 25.0 | 25.0 |
| NETWORK | 5 | 20.0 | 20.0 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| direct:first_name | 310 | 5.8 | 5.8 |
| direct:last_name | 175 | 18.3 | 18.3 |
| direct:medical_record_number | 172 | 65.7 | 65.7 |
| direct:date_of_birth | 107 | 100.0 | 100.0 |
| indirect:date | 86 | 91.9 | 89.5 |
| indirect:occupation | 83 | 2.4 | 0.0 |
| direct:health_plan_beneficiary_number | 78 | 48.7 | 44.9 |
| indirect:blood_type | 55 | 34.5 | 34.5 |
| indirect:gender | 50 | 0.0 | 0.0 |
| direct:email | 49 | 100.0 | 100.0 |
| indirect:company_name | 41 | 17.1 | 17.1 |
| direct:phone_number | 38 | 100.0 | 100.0 |
| indirect:age | 26 | 0.0 | 0.0 |
| direct:certificate_license_number | 25 | 0.0 | 0.0 |
| indirect:county | 24 | 0.0 | 0.0 |
| direct:biometric_identifier | 19 | 63.2 | 0.0 |
| direct:street_address | 15 | 80.0 | 66.7 |
| indirect:time | 15 | 80.0 | 80.0 |
| indirect:race_ethnicity | 14 | 7.1 | 7.1 |
| direct:employee_id | 14 | 0.0 | 0.0 |
| indirect:city | 14 | 28.6 | 21.4 |
| indirect:employment_status | 14 | 0.0 | 0.0 |
| indirect:state | 12 | 25.0 | 25.0 |
| indirect:date_time | 12 | 91.7 | 91.7 |
| indirect:language | 12 | 0.0 | 0.0 |
| indirect:religious_belief | 10 | 0.0 | 0.0 |
| direct:unique_id | 10 | 40.0 | 40.0 |
| direct:url | 9 | 100.0 | 100.0 |
| indirect:country | 8 | 0.0 | 0.0 |
| direct:ssn | 7 | 85.7 | 85.7 |
| direct:credit_debit_card | 7 | 28.6 | 28.6 |
| indirect:sexuality | 7 | 0.0 | 0.0 |
| direct:fax_number | 6 | 100.0 | 100.0 |
| direct:password | 6 | 33.3 | 33.3 |
| direct:cvv | 6 | 16.7 | 16.7 |
| direct:swift_bic | 6 | 83.3 | 83.3 |
| indirect:education_level | 6 | 0.0 | 0.0 |
| direct:device_identifier | 5 | 20.0 | 20.0 |
| direct:pin | 4 | 0.0 | 0.0 |
| direct:customer_id | 4 | 0.0 | 0.0 |
| direct:bank_routing_number | 4 | 50.0 | 50.0 |
| indirect:postcode | 4 | 100.0 | 100.0 |
| direct:user_name | 3 | 0.0 | 0.0 |
| direct:tax_id | 2 | 100.0 | 100.0 |
| indirect:political_view | 2 | 0.0 | 0.0 |
| direct:http_cookie | 2 | 0.0 | 0.0 |
| direct:account_number | 1 | 100.0 | 100.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| Health Insurance Card | 47 | 40.4 | 40.4 |
| Medical Certificate | 44 | 29.5 | 27.3 |
| Emergency Information Form | 43 | 48.8 | 48.8 |
| Wellness Plan | 39 | 51.3 | 51.3 |
| Chronic Disease Management Plan | 37 | 35.1 | 35.1 |
| Age Verification | 35 | 31.4 | 28.6 |
| Advance Directive | 34 | 17.6 | 17.6 |
| Health Questionnaire | 33 | 39.4 | 39.4 |
| Healthcare Benefits Summary | 33 | 42.4 | 33.3 |
| Referral Letter | 33 | 33.3 | 33.3 |
| Immunization Record | 33 | 51.5 | 51.5 |
| Healthcare Proxy Form | 33 | 36.4 | 36.4 |
| Care Coordination Plan | 33 | 36.4 | 33.3 |
| Employment Contract | 33 | 3.0 | 3.0 |
| school biometric access profile | 32 | 43.8 | 28.1 |
| Therapy Progress Notes | 32 | 21.9 | 21.9 |
| Respite Care Plan | 30 | 26.7 | 26.7 |
| Surgical Record | 28 | 57.1 | 53.6 |
| Palliative Care Plan | 27 | 18.5 | 14.8 |
| Substance Abuse Treatment Plan | 26 | 19.2 | 19.2 |
| Arthritis Management Plan | 24 | 33.3 | 29.2 |
| SWIFT Code Document | 24 | 45.8 | 41.7 |
| Alzheimer's Care Plan | 24 | 37.5 | 37.5 |
| Discharge Summary | 24 | 33.3 | 33.3 |
| Health Screening Form | 23 | 39.1 | 39.1 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| Health Insurance Card | 8 | 37 | 37.8 | 36.1 | 50.0 | 83.7 | 1.193 |
| Emergency Information Form | 6 | 35 | 57.1 | 61.3 | 12.5 | 97.7 | 0.0 |
| Medical Certificate | 6 | 27 | 37.0 | 40.0 | 17.6 | 98.4 | 0.0 |
| Age Verification | 5 | 24 | 45.8 | 47.8 | 0.0 | 99.2 | 0.0 |
| Health Questionnaire | 5 | 21 | 57.1 | 60.0 | 8.3 | 100.0 | 0.0 |
| Healthcare Benefits Summary | 5 | 19 | 52.6 | 52.6 | 28.6 | 91.9 | 0.217 |
| Health Card | 4 | 16 | 43.8 | 46.7 | 0.0 | 79.8 | 1.316 |
| Immunization Record | 4 | 22 | 50.0 | 52.9 | 54.5 | 84.0 | 0.469 |
| SWIFT Code Document | 4 | 15 | 73.3 | 73.3 | 0.0 | 86.5 | 0.82 |
| school biometric access profile | 4 | 26 | 42.3 | 42.9 | 50.0 | 98.8 | 0.0 |
| Advance Directive | 3 | 17 | 35.3 | 50.0 | 0.0 | 79.0 | 0.362 |
| Allergy Information | 3 | 12 | 58.3 | 58.3 | 10.0 | 86.0 | 0.782 |
| Care Coordination Plan | 3 | 20 | 35.0 | 43.8 | 38.5 | 100.0 | 0.0 |
| Chronic Disease Management Plan | 3 | 28 | 39.3 | 47.8 | 22.2 | 100.0 | 0.0 |
| Credit Card Information | 3 | 12 | 16.7 | 16.7 | 14.3 | 87.2 | 0.639 |
| Discharge Summary | 3 | 16 | 31.2 | 45.5 | 37.5 | 100.0 | 0.0 |
| Health Screening Form | 3 | 17 | 47.1 | 57.1 | 16.7 | 100.0 | 0.0 |
| Healthcare Provider Agreement | 3 | 10 | 30.0 | 22.2 | 41.7 | 96.6 | 0.0 |
| Insurance Claim Form | 3 | 15 | 66.7 | 66.7 | 50.0 | 100.0 | 0.0 |
| Lab Report | 3 | 12 | 66.7 | 66.7 | 44.4 | 83.0 | 0.996 |
| Medical Blood Test Results | 3 | 12 | 41.7 | 40.0 | 50.0 | 66.7 | 1.693 |
| Medical Record | 3 | 8 | 50.0 | 50.0 | 28.6 | 100.0 | 0.0 |
| Medical Research Data | 3 | 12 | 41.7 | 55.6 | 50.0 | 89.0 | 0.625 |
| Respite Care Plan | 3 | 23 | 34.8 | 61.5 | 0.0 | 99.5 | 0.0 |
| Substance Abuse Treatment Plan | 3 | 22 | 22.7 | 41.7 | 0.0 | 100.0 | 0.0 |
| Wellness Plan | 3 | 27 | 55.6 | 76.5 | 41.7 | 99.1 | 0.0 |
| customer payment worksheet | 3 | 11 | 9.1 | 9.1 | 50.0 | 100.0 | 0.0 |
| lab specimen label | 3 | 15 | 33.3 | 35.7 | 71.4 | 69.1 | 0.0 |
| Allergy List | 2 | 7 | 57.1 | 57.1 | 42.9 | 100.0 | 0.0 |
| Alzheimer's Care Plan | 2 | 17 | 23.5 | 30.8 | 71.4 | 100.0 | 0.0 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 5234 | 97.6 |
| CONTACT | 2875 | 99.8 |
| tier:indirect | 2850 | 86.2 |
| DATE | 2315 | 95.0 |
| GOV_ID | 1446 | 98.5 |
| ORG | 471 | 41.2 |
| ADDRESS | 374 | 80.2 |
| NAME | 252 | 92.9 |
| FIN_ID | 148 | 95.9 |
| SECRET | 139 | 100.0 |
| HEALTH | 64 | 100.0 |

## dev_work (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| NAME | 1749 | 0.5 | 0.5 |
| DATE | 986 | 100.0 | 91.9 |
| CONTACT | 478 | 100.0 | 100.0 |
| DEMOGRAPHIC | 340 | 5.9 | 4.4 |
| ORG | 297 | 8.4 | 2.4 |
| ADDRESS | 241 | 38.6 | 38.6 |
| FIN_ID | 144 | 29.9 | 29.2 |
| NETWORK | 48 | 66.7 | 66.7 |
| GOV_ID | 18 | 100.0 | 100.0 |
| SECRET | 16 | 0.0 | 0.0 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| direct:name | 1118 | 0.8 | 0.7 |
| indirect:date | 506 | 100.0 | 100.0 |
| direct:first_name | 421 | 0.0 | 0.0 |
| indirect:occupation | 304 | 6.6 | 4.9 |
| direct:email | 300 | 100.0 | 100.0 |
| indirect:company | 297 | 8.4 | 2.4 |
| indirect:date_time | 258 | 100.0 | 69.0 |
| indirect:time | 204 | 100.0 | 100.0 |
| direct:user_name | 189 | 0.0 | 0.0 |
| direct:phone_number | 178 | 100.0 | 100.0 |
| indirect:city | 145 | 11.0 | 11.0 |
| direct:employee_id | 104 | 2.9 | 1.9 |
| direct:street_address | 32 | 90.6 | 90.6 |
| indirect:state | 32 | 50.0 | 50.0 |
| indirect:postcode | 32 | 100.0 | 100.0 |
| direct:last_name | 21 | 0.0 | 0.0 |
| direct:date_of_birth | 18 | 100.0 | 100.0 |
| direct:ssn | 18 | 100.0 | 100.0 |
| indirect:gender | 18 | 0.0 | 0.0 |
| indirect:employment_status | 18 | 0.0 | 0.0 |
| direct:device_identifier | 16 | 0.0 | 0.0 |
| direct:ipv4 | 16 | 100.0 | 100.0 |
| direct:mac_address | 16 | 100.0 | 100.0 |
| direct:password | 16 | 0.0 | 0.0 |
| direct:account_number | 16 | 100.0 | 100.0 |
| direct:credit_debit_card | 14 | 100.0 | 100.0 |
| direct:bank_routing_number | 10 | 100.0 | 100.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| email_thread | 1256 | 46.1 | 38.7 |
| chat_log | 753 | 46.5 | 46.2 |
| meeting_notes | 465 | 32.3 | 32.3 |
| hr_record | 394 | 56.6 | 56.3 |
| comp_table | 313 | 7.0 | 6.7 |
| org_chart | 291 | 8.9 | 8.9 |
| offer_letter | 266 | 41.0 | 38.0 |
| perf_review | 219 | 22.8 | 22.8 |
| it_ticket | 184 | 47.8 | 47.8 |
| expense_report | 176 | 60.8 | 60.8 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| email_thread | 40 | 851 | 39.7 | 46.7 | 59.5 | 99.1 | 0.06 |
| chat_log | 30 | 387 | 2.6 | 4.5 | 92.9 | 100.0 | 0.0 |
| meeting_notes | 22 | 253 | 5.1 | 7.0 | 64.6 | 100.0 | 0.0 |
| comp_table | 18 | 188 | 1.1 | 1.4 | 16.0 | 79.9 | 1.22 |
| hr_record | 18 | 235 | 59.6 | 62.0 | 52.2 | 97.5 | 0.0 |
| it_ticket | 16 | 144 | 36.1 | 36.1 | 90.0 | 94.7 | 1.8 |
| perf_review | 16 | 137 | 0.0 | 0.0 | 61.0 | 100.0 | 0.0 |
| expense_report | 14 | 62 | 32.3 | 32.3 | 76.3 | 94.1 | 1.341 |
| offer_letter | 14 | 112 | 39.3 | 41.8 | 42.2 | 99.7 | 0.0 |
| org_chart | 12 | 134 | 6.0 | 8.7 | 11.5 | 100.0 | 0.0 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 13874 | 97.3 |
| tier:indirect | 12872 | 99.9 |
| DATE | 11993 | 100.0 |
| CONTACT | 11381 | 100.0 |
| ADDRESS | 1409 | 73.5 |
| ORG | 879 | 98.1 |
| NETWORK | 486 | 100.0 |
| FIN_ID | 400 | 100.0 |
| GOV_ID | 198 | 100.0 |

## dev_finance_v2 (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| ADDRESS | 1151 | 69.2 | 69.2 |
| FIN_ID | 713 | 59.0 | 57.9 |
| NAME | 572 | 17.3 | 17.3 |
| DATE | 558 | 77.2 | 75.3 |
| ORG | 287 | 45.3 | 42.5 |
| CONTACT | 285 | 100.0 | 100.0 |
| GOV_ID | 162 | 60.5 | 60.5 |
| NETWORK | 54 | 100.0 | 100.0 |
| DEMOGRAPHIC | 42 | 16.7 | 4.8 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| direct:name | 418 | 23.7 | 23.7 |
| indirect:date | 385 | 67.0 | 67.0 |
| indirect:postcode | 322 | 87.6 | 87.6 |
| indirect:city | 312 | 50.6 | 50.6 |
| indirect:company | 287 | 45.3 | 42.5 |
| indirect:state | 269 | 48.0 | 48.0 |
| direct:street_address | 233 | 97.4 | 97.4 |
| direct:account_number | 192 | 69.8 | 69.8 |
| direct:phone_number | 149 | 100.0 | 100.0 |
| direct:email | 136 | 100.0 | 100.0 |
| direct:bank_routing_number | 120 | 60.0 | 60.0 |
| direct:date_of_birth | 117 | 100.0 | 100.0 |
| direct:customer_id | 94 | 16.0 | 16.0 |
| direct:swift_bic | 90 | 77.8 | 68.9 |
| direct:iban | 89 | 100.0 | 100.0 |
| direct:first_name | 77 | 0.0 | 0.0 |
| direct:last_name | 77 | 0.0 | 0.0 |
| direct:tax_id | 66 | 42.4 | 42.4 |
| direct:ssn | 64 | 100.0 | 100.0 |
| direct:ipv4 | 54 | 100.0 | 100.0 |
| direct:employee_id | 50 | 4.0 | 4.0 |
| indirect:occupation | 42 | 16.7 | 4.8 |
| direct:credit_debit_card | 39 | 100.0 | 100.0 |
| direct:cvv | 39 | 0.0 | 0.0 |
| indirect:date_time | 29 | 100.0 | 100.0 |
| indirect:time | 27 | 100.0 | 59.3 |
| indirect:country | 15 | 0.0 | 0.0 |
| direct:driver_license_number | 13 | 0.0 | 0.0 |
| direct:passport_number | 6 | 16.7 | 16.7 |
| direct:health_plan_beneficiary_number | 5 | 100.0 | 100.0 |
| direct:vehicle_identifier | 4 | 0.0 | 0.0 |
| direct:license_plate | 4 | 0.0 | 0.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| csv_export | 940 | 49.1 | 49.1 |
| loan_application | 339 | 82.9 | 82.3 |
| bank_statement | 322 | 35.1 | 34.5 |
| invoice | 297 | 59.3 | 58.9 |
| kyc_form | 261 | 64.0 | 64.0 |
| nacha_ach | 260 | 40.0 | 40.0 |
| insurance_claim | 246 | 76.4 | 76.4 |
| swift_mt103 | 210 | 83.8 | 80.0 |
| contract | 208 | 68.8 | 65.9 |
| tax_w2 | 182 | 65.4 | 64.3 |
| tax_1099 | 169 | 65.7 | 65.7 |
| brokerage_statement | 154 | 48.7 | 48.7 |
| iso20022_xml | 140 | 100.0 | 100.0 |
| trade_confirmation | 96 | 68.8 | 57.3 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| csv_export | 20 | 614 | 50.8 | 51.1 | 46.0 | 99.3 | 0.618 |
| bank_statement | 16 | 82 | 57.3 | 62.7 | 27.5 | 79.0 | 2.278 |
| insurance_claim | 15 | 146 | 75.3 | 75.3 | 78.0 | 96.6 | 0.0 |
| invoice | 15 | 132 | 75.8 | 75.8 | 46.1 | 97.2 | 1.858 |
| kyc_form | 15 | 135 | 66.7 | 66.7 | 61.1 | 97.1 | 0.0 |
| loan_application | 15 | 159 | 84.9 | 84.9 | 81.1 | 94.4 | 0.368 |
| brokerage_statement | 14 | 98 | 57.1 | 57.1 | 33.9 | 51.1 | 5.378 |
| iso20022_xml | 14 | 91 | 100.0 | 100.0 | 100.0 | 97.0 | 0.964 |
| swift_mt103 | 14 | 140 | 85.7 | 85.7 | 80.0 | 97.5 | 0.0 |
| tax_1099 | 13 | 78 | 69.2 | 69.2 | 62.6 | 95.5 | 0.0 |
| tax_w2 | 13 | 91 | 42.9 | 42.9 | 87.9 | 85.2 | 1.301 |
| contract | 12 | 98 | 56.1 | 69.6 | 80.0 | 94.9 | 0.0 |
| nacha_ach | 12 | 224 | 30.4 | 30.4 | 100.0 | 71.2 | 4.747 |
| trade_confirmation | 12 | 48 | 50.0 | 50.0 | 87.5 | 77.5 | 0.704 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 24661 | 92.9 |
| ADDRESS | 9174 | 89.6 |
| tier:indirect | 8609 | 84.1 |
| CONTACT | 6416 | 93.4 |
| FIN_ID | 5679 | 93.5 |
| DATE | 4662 | 100.0 |
| ORG | 3947 | 65.4 |
| NAME | 1676 | 100.0 |
| GOV_ID | 984 | 100.0 |
| NETWORK | 732 | 100.0 |

## dev_work_hard (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| NAME | 2036 | 0.2 | 0.2 |
| DATE | 843 | 100.0 | 100.0 |
| CONTACT | 440 | 96.6 | 96.6 |
| ADDRESS | 261 | 52.1 | 52.1 |
| GOV_ID | 174 | 67.2 | 67.2 |
| DEMOGRAPHIC | 114 | 2.6 | 2.6 |
| ORG | 99 | 7.1 | 0.0 |
| FIN_ID | 75 | 46.7 | 46.7 |
| NETWORK | 58 | 100.0 | 100.0 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| direct:name | 952 | 0.4 | 0.4 |
| direct:first_name | 653 | 0.0 | 0.0 |
| direct:user_name | 431 | 0.0 | 0.0 |
| indirect:time | 349 | 100.0 | 100.0 |
| indirect:date | 331 | 100.0 | 100.0 |
| direct:email | 200 | 100.0 | 100.0 |
| direct:phone_number | 152 | 90.1 | 90.1 |
| indirect:date_time | 143 | 100.0 | 100.0 |
| indirect:occupation | 114 | 2.6 | 2.6 |
| indirect:company | 99 | 7.1 | 0.0 |
| direct:national_id | 92 | 77.2 | 77.2 |
| direct:url | 88 | 100.0 | 100.0 |
| direct:street_address | 83 | 57.8 | 57.8 |
| indirect:city | 83 | 57.8 | 57.8 |
| direct:ipv4 | 58 | 100.0 | 100.0 |
| indirect:postcode | 55 | 36.4 | 36.4 |
| direct:ssn | 47 | 97.9 | 97.9 |
| indirect:state | 40 | 50.0 | 50.0 |
| direct:tax_id | 35 | 0.0 | 0.0 |
| direct:employee_id | 20 | 0.0 | 0.0 |
| direct:date_of_birth | 20 | 100.0 | 100.0 |
| direct:bank_routing_number | 20 | 0.0 | 0.0 |
| direct:account_number | 20 | 100.0 | 100.0 |
| direct:credit_debit_card | 15 | 100.0 | 100.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| chat_log | 952 | 42.3 | 42.3 |
| email_thread | 915 | 40.7 | 40.7 |
| meeting_notes | 479 | 36.1 | 35.9 |
| it_ticket | 392 | 50.0 | 50.0 |
| hr_record | 360 | 55.6 | 55.6 |
| offer_letter | 340 | 30.0 | 29.4 |
| comp_table | 317 | 31.5 | 31.5 |
| expense_report | 180 | 34.4 | 32.2 |
| perf_review | 165 | 12.1 | 12.1 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| email_thread | 35 | 731 | 28.4 | 31.9 | 89.1 | 99.0 | 0.293 |
| chat_log | 30 | 610 | 10.0 | 16.2 | 100.0 | 95.7 | 0.303 |
| meeting_notes | 25 | 325 | 10.8 | 11.8 | 89.6 | 96.3 | 0.728 |
| comp_table | 20 | 218 | 44.5 | 44.5 | 3.0 | 96.0 | 0.325 |
| hr_record | 20 | 220 | 27.3 | 29.0 | 100.0 | 93.0 | 0.387 |
| it_ticket | 20 | 334 | 41.3 | 46.4 | 100.0 | 91.8 | 2.141 |
| offer_letter | 20 | 240 | 33.3 | 33.3 | 22.0 | 97.1 | 0.467 |
| expense_report | 15 | 90 | 31.1 | 31.1 | 37.8 | 100.0 | 0.0 |
| perf_review | 15 | 118 | 0.0 | 0.0 | 42.5 | 100.0 | 0.0 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 20056 | 95.5 |
| CONTACT | 15089 | 97.1 |
| tier:indirect | 8913 | 98.8 |
| DATE | 8670 | 100.0 |
| ADDRESS | 1859 | 86.2 |
| GOV_ID | 1658 | 92.0 |
| NETWORK | 779 | 100.0 |
| FIN_ID | 541 | 96.7 |
| ORG | 243 | 55.6 |
| SECRET | 130 | 56.9 |

## dev_finance_hard (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| NAME | 1022 | 4.6 | 4.6 |
| DATE | 623 | 58.4 | 58.4 |
| ADDRESS | 470 | 40.4 | 40.4 |
| FIN_ID | 318 | 92.1 | 88.1 |
| CONTACT | 259 | 92.7 | 92.7 |
| ORG | 246 | 23.2 | 19.1 |
| GOV_ID | 177 | 46.9 | 46.9 |
| DEMOGRAPHIC | 25 | 4.0 | 4.0 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| direct:name | 655 | 7.2 | 7.2 |
| indirect:date | 467 | 44.5 | 44.5 |
| direct:first_name | 358 | 0.0 | 0.0 |
| indirect:company | 246 | 23.2 | 19.1 |
| direct:phone_number | 153 | 87.6 | 87.6 |
| direct:street_address | 145 | 47.6 | 47.6 |
| indirect:city | 136 | 21.3 | 21.3 |
| indirect:date_time | 131 | 100.0 | 100.0 |
| direct:account_number | 123 | 90.2 | 79.7 |
| indirect:postcode | 110 | 58.2 | 58.2 |
| direct:email | 106 | 100.0 | 100.0 |
| direct:iban | 84 | 97.6 | 97.6 |
| indirect:state | 65 | 43.1 | 43.1 |
| direct:tax_id | 64 | 29.7 | 29.7 |
| direct:swift_bic | 50 | 100.0 | 100.0 |
| direct:ssn | 48 | 81.2 | 81.2 |
| direct:bank_routing_number | 41 | 73.2 | 73.2 |
| indirect:occupation | 25 | 4.0 | 4.0 |
| direct:date_of_birth | 25 | 100.0 | 100.0 |
| direct:national_id | 25 | 100.0 | 100.0 |
| direct:customer_id | 20 | 100.0 | 100.0 |
| direct:license_plate | 20 | 0.0 | 0.0 |
| direct:vehicle_identifier | 20 | 0.0 | 0.0 |
| indirect:country | 14 | 0.0 | 0.0 |
| direct:last_name | 9 | 0.0 | 0.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| bank_statement | 589 | 10.9 | 10.4 |
| loan_application | 500 | 51.4 | 48.4 |
| client_chat | 448 | 47.3 | 47.3 |
| payment_message | 406 | 55.7 | 55.4 |
| kyc_form | 375 | 33.3 | 32.8 |
| insurance_claim | 280 | 41.8 | 41.1 |
| invoice | 260 | 35.0 | 35.0 |
| tax_w2 | 90 | 37.8 | 37.8 |
| swift_mt103 | 72 | 87.5 | 87.5 |
| iso20022_xml | 66 | 66.7 | 66.7 |
| tax_1099 | 54 | 77.8 | 77.8 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| payment_message | 30 | 316 | 51.6 | 54.3 | 70.0 | 92.1 | 1.69 |
| bank_statement | 25 | 205 | 12.2 | 12.2 | 10.2 | 38.7 | 5.366 |
| kyc_form | 25 | 286 | 42.7 | 42.7 | 3.4 | 94.8 | 0.883 |
| loan_application | 25 | 275 | 30.2 | 30.2 | 77.3 | 94.6 | 0.234 |
| client_chat | 20 | 282 | 25.5 | 36.5 | 84.3 | 100.0 | 0.0 |
| insurance_claim | 20 | 220 | 33.6 | 33.6 | 71.7 | 96.7 | 0.41 |
| invoice | 20 | 160 | 45.6 | 45.6 | 18.0 | 88.5 | 2.468 |
| iso20022_xml | 11 | 55 | 60.0 | 60.0 | 100.0 | 96.0 | 0.697 |
| swift_mt103 | 9 | 63 | 100.0 | 100.0 | 0.0 | 100.0 | 0.0 |
| tax_w2 | 9 | 54 | 46.3 | 46.3 | 25.0 | 100.0 | 0.0 |
| tax_1099 | 6 | 30 | 80.0 | 80.0 | 75.0 | 85.8 | 2.19 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 15003 | 85.8 |
| CONTACT | 7133 | 74.5 |
| tier:indirect | 6215 | 100.0 |
| DATE | 5050 | 100.0 |
| FIN_ID | 4368 | 100.0 |
| ADDRESS | 2407 | 94.2 |
| ORG | 1165 | 100.0 |
| NAME | 575 | 100.0 |
| GOV_ID | 520 | 66.2 |

## dev_payments_struct (dev)

### Recall per coarse type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| FIN_ID | 1276 | 64.9 | 64.3 |
| ADDRESS | 1125 | 78.4 | 78.4 |
| DATE | 727 | 59.3 | 59.3 |
| NAME | 651 | 45.0 | 43.9 |
| ORG | 512 | 77.7 | 76.8 |
| CONTACT | 227 | 97.8 | 97.8 |
| GOV_ID | 171 | 71.3 | 71.3 |
| DEMOGRAPHIC | 71 | 2.8 | 2.8 |

### Recall per fine label (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| indirect:date | 521 | 50.9 | 50.9 |
| indirect:company | 512 | 77.7 | 76.8 |
| direct:name | 461 | 63.1 | 61.6 |
| indirect:city | 376 | 72.3 | 72.3 |
| direct:street_address | 371 | 94.6 | 94.6 |
| direct:swift_bic | 363 | 78.2 | 76.3 |
| direct:account_number | 317 | 50.8 | 50.8 |
| indirect:postcode | 263 | 77.2 | 77.2 |
| direct:bank_routing_number | 241 | 68.0 | 68.0 |
| direct:iban | 240 | 88.8 | 88.8 |
| direct:email | 142 | 100.0 | 100.0 |
| indirect:date_time | 122 | 67.2 | 67.2 |
| indirect:state | 115 | 48.7 | 48.7 |
| direct:employee_id | 106 | 1.9 | 0.9 |
| direct:ssn | 99 | 100.0 | 100.0 |
| direct:phone_number | 85 | 94.1 | 94.1 |
| direct:date_of_birth | 84 | 100.0 | 100.0 |
| direct:first_name | 83 | 0.0 | 0.0 |
| direct:last_name | 78 | 0.0 | 0.0 |
| indirect:occupation | 71 | 2.8 | 2.8 |
| direct:tax_id | 60 | 28.3 | 28.3 |
| direct:user_name | 29 | 6.9 | 6.9 |
| direct:national_id | 10 | 60.0 | 60.0 |
| direct:customer_id | 9 | 44.4 | 44.4 |
| direct:passport_number | 2 | 0.0 | 0.0 |

### Recall per document type (raw labels)

| | n | ≥50% | ≥90% |
|---|---:|---:|---:|
| csv_payroll | 671 | 59.6 | 59.5 |
| iso20022_pain001 | 565 | 94.0 | 94.0 |
| iso20022_pacs008 | 359 | 94.4 | 94.4 |
| nacha_ach | 356 | 41.0 | 40.4 |
| iso20022_camt053 | 348 | 96.8 | 96.0 |
| swift_mt940 | 336 | 11.9 | 11.9 |
| swift_mt103 | 322 | 71.4 | 68.9 |
| csv_vendor_master | 280 | 56.8 | 56.1 |
| edifact_paymul | 240 | 85.4 | 85.4 |
| json_hr_record | 212 | 60.8 | 60.8 |
| iso20022_camt054 | 179 | 96.6 | 95.0 |
| json_bank_transactions | 178 | 59.6 | 59.0 |
| tax_1099 | 171 | 51.5 | 51.5 |
| tax_w2 | 163 | 65.6 | 65.6 |
| fix_execution_report | 152 | 41.4 | 41.4 |
| edifact_invoic | 146 | 82.2 | 82.2 |
| fix_allocation | 82 | 6.1 | 6.1 |

### Per document type (`bench/score.py`, raw labels; largest 30 types)

| doc_type | docs | direct n | direct ≥50 | direct all-mentions | indirect ≥50 | char P | FP / 1k chars |
|---|---:|---:|---:|---:|---:|---:|---:|
| iso20022_pain001 | 18 | 322 | 95.3 | 95.1 | 92.2 | 93.9 | 0.966 |
| swift_mt103 | 18 | 222 | 75.2 | 75.1 | 63.0 | 80.0 | 2.136 |
| iso20022_pacs008 | 16 | 197 | 94.4 | 94.4 | 94.4 | 85.5 | 0.67 |
| iso20022_camt053 | 14 | 153 | 97.4 | 97.4 | 96.4 | 96.2 | 0.558 |
| nacha_ach | 14 | 265 | 26.0 | 26.0 | 84.6 | 74.5 | 3.342 |
| swift_mt940 | 14 | 181 | 22.1 | 22.1 | 0.0 | 93.8 | 0.831 |
| tax_1099 | 12 | 87 | 82.8 | 82.8 | 19.1 | 97.1 | 0.37 |
| tax_w2 | 12 | 79 | 49.4 | 49.4 | 81.0 | 87.9 | 0.779 |
| csv_payroll | 10 | 488 | 56.6 | 57.1 | 67.8 | 100.0 | 0.0 |
| fix_execution_report | 10 | 88 | 71.6 | 71.3 | 0.0 | 90.5 | 0.767 |
| iso20022_camt054 | 10 | 90 | 95.6 | 95.5 | 97.8 | 99.4 | 0.038 |
| json_bank_transactions | 10 | 83 | 72.3 | 72.3 | 48.4 | 86.2 | 0.806 |
| json_hr_record | 10 | 122 | 63.9 | 63.9 | 56.7 | 96.9 | 0.391 |
| csv_vendor_master | 8 | 175 | 77.7 | 77.7 | 21.9 | 100.0 | 0.0 |
| edifact_invoic | 8 | 59 | 96.6 | 96.6 | 72.4 | 69.1 | 10.562 |
| edifact_paymul | 8 | 111 | 99.1 | 98.9 | 73.6 | 92.0 | 3.348 |
| fix_allocation | 8 | 58 | 8.6 | 8.6 | 0.0 | 58.3 | 1.387 |

### Character precision by predicted type (policy-adjusted gold)

| predicted | chars | precision |
|---|---:|---:|
| tier:direct | 37409 | 87.8 |
| tier:indirect | 11043 | 99.4 |
| FIN_ID | 10149 | 93.7 |
| ADDRESS | 9406 | 90.3 |
| CONTACT | 8134 | 80.9 |
| NAME | 6475 | 99.8 |
| ORG | 5690 | 99.0 |
| DATE | 5353 | 99.9 |
| SECRET | 1921 | 24.8 |
| GOV_ID | 1324 | 100.0 |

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
