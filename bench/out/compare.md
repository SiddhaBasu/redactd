# redactd vs other PII detectors

100 documents per held-out set (none used for tuning). Recall: share of gold entities with at least 50% of
their characters redacted (direct identifiers / indirect identifiers). Precision, recall and F1 are per
character. Speed: ms per 1,000 characters on 4 CPU threads (this cloud container). hard20: 20 hand-written adversarial cases
(seen during development, so not a held-out number).

## Recall: did anything private get through? (higher is better)

| Tool | Direct recall | Direct recall, full coverage | Indirect recall | Docs with no direct miss | Docs with no miss at all |
|---|---|---|---|---|---|
| redactd Fast (rules) | 45.0 | 43.0 | 54.9 | 7.4 | 5.5 |
| redactd Standard | 99.7 | 99.4 | 96.6 | 98.9 | 95.2 |
| redactd Thorough | 99.7 | 99.6 | 96.9 | 99.2 | 95.8 |
| Presidio (spaCy lg + recognizers) | 76.1 | 66.8 | 45.9 | 35.5 | 15.8 |
| GLiNER-PII base (knowledgator) | 89.7 | 85.7 | 87.4 | 67.7 | 61.5 |
| OpenMed PII (base) | 95.9 | 91.8 | 82.7 | 86.2 | 72.8 |
| GLiNER multi-PII (urchade) | 84.0 | 83.4 | 85.2 | 60.3 | 54.5 |
| GLiNER bi-large (Gretel) | 69.1 | 68.5 | 23.5 | 36.9 | 21.0 |
| GLiNER-PII (NVIDIA) | 92.3 | 88.1 | 91.5 | 73.7 | 67.0 |
| redactd Standard, before the false-positive filter | 99.7 | 99.4 | 97.3 | 98.9 | 95.5 |
| redactd Thorough, before the false-positive filter | 99.7 | 99.6 | 97.6 | 99.2 | 96.0 |

## Over-redaction: how much harmless text was blacked out? (lower FP and over-redaction, higher precision is better)

| Tool | Char precision | Span precision | False-positive redactions per 1k chars | Over-redaction (redacted ÷ needed) |
|---|---|---|---|---|
| redactd Fast (rules) | 80.8 | 81.4 | 0.94 | 0.70 |
| redactd Standard | 63.9 | 59.7 | 6.20 | 1.71 |
| redactd Thorough | 57.0 | 53.8 | 8.04 | 1.96 |
| Presidio (spaCy lg + recognizers) | 73.2 | 74.7 | 2.08 | 0.90 |
| GLiNER-PII base (knowledgator) | 71.1 | 69.2 | 4.13 | 1.28 |
| OpenMed PII (base) | 80.2 | 84.8 | 1.35 | 1.14 |
| GLiNER multi-PII (urchade) | 66.9 | 65.4 | 3.99 | 1.26 |
| GLiNER bi-large (Gretel) | 96.5 | 95.1 | 0.15 | 0.58 |
| GLiNER-PII (NVIDIA) | 76.1 | 77.6 | 2.86 | 1.19 |
| redactd Standard, before the false-positive filter | 61.8 | 56.9 | 7.16 | 1.79 |
| redactd Thorough, before the false-positive filter | 55.0 | 51.3 | 9.04 | 2.05 |

## Combined, labels and cost

| Tool | Char recall | Char F1 | Char F2 (recall ×2) | Type accuracy | ms / 1k chars |
|---|---|---|---|---|---|
| redactd Fast (rules) | 53.1 | 63.0 | 56.5 | 94.4 | 2 |
| redactd Standard | 98.1 | 75.9 | 86.9 | 92.5 | 75 |
| redactd Thorough | 98.4 | 70.6 | 83.9 | 92.1 | 477 |
| Presidio (spaCy lg + recognizers) | 62.6 | 67.1 | 64.2 | 80.7 | 37 |
| GLiNER-PII base (knowledgator) | 84.9 | 76.5 | 81.0 | 95.6 | 338 |
| OpenMed PII (base) | 89.3 | 84.3 | 87.1 | 96.9 | 265 |
| GLiNER multi-PII (urchade) | 80.7 | 72.6 | 77.1 | 93.0 | 658 |
| GLiNER bi-large (Gretel) | 56.2 | 70.3 | 61.0 | 96.7 | 1162 |
| GLiNER-PII (NVIDIA) | 86.7 | 80.4 | 83.8 | 95.0 | 1468 |
| redactd Standard, before the false-positive filter | 98.3 | 74.2 | 86.0 | 92.3 | 89 |
| redactd Thorough, before the false-positive filter | 98.5 | 69.0 | 82.9 | 91.9 | 532 |

## Hard cases (20 hand-written adversarial texts; seen during development)

| Tool | Must-redact caught | Traps wrongly redacted | False-positive redactions |
|---|---|---|---|
| redactd Fast (rules) | 50/119 | 2/63 | 7 |
| redactd Standard | 117/119 | 40/63 | 75 |
| redactd Thorough | 117/119 | 41/63 | 80 |
| Presidio (spaCy lg + recognizers) | 69/119 | 12/63 | 19 |
| GLiNER-PII base (knowledgator) | 102/119 | 37/63 | 63 |
| OpenMed PII (base) | 94/119 | 8/63 | 10 |
| GLiNER multi-PII (urchade) | 95/119 | 31/63 | 38 |
| GLiNER bi-large (Gretel) | 62/119 | 1/63 | 1 |
| GLiNER-PII (NVIDIA) | 102/119 | 20/63 | 33 |
| redactd Standard, before the false-positive filter | 117/119 | 46/63 | 85 |
| redactd Thorough, before the false-positive filter | 117/119 | 46/63 | 89 |
Entity recall columns pool all four sets (weighted by entity count); every other column is the mean of the four sets.

## Per set

### eval_gretel_fin_holdout

| Tool | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | Char R | Char F1 |
|---|---|---|---|---|---|---|---|
| redactd Fast (rules) | 42.0 | 39.6 | 61.5 | 56.4 | 49.6 | 52.5 | 51.0 |
| redactd Standard | 98.8 | 97.6 | 94.4 | 92.2 | 35.1 | 96.3 | 51.4 |
| redactd Thorough | 98.8 | 97.9 | 94.4 | 94.4 | 29.6 | 96.9 | 45.4 |
| Presidio (spaCy lg + recognizers) | 58.3 | 45.6 | 27.9 | 25.7 | 38.5 | 45.3 | 41.6 |
| GLiNER-PII base (knowledgator) | 83.8 | 68.2 | 85.5 | 79.3 | 41.9 | 78.2 | 54.6 |
| OpenMed PII (base) | 90.4 | 73.6 | 46.4 | 44.7 | 53.7 | 72.6 | 61.7 |
| GLiNER multi-PII (urchade) | 70.3 | 68.5 | 79.3 | 78.8 | 43.1 | 73.4 | 54.3 |
| GLiNER bi-large (Gretel) | 66.1 | 65.2 | 9.5 | 7.8 | 87.9 | 46.9 | 61.2 |
| GLiNER-PII (NVIDIA) | 92.5 | 73.6 | 73.2 | 68.2 | 50.0 | 80.3 | 61.6 |
| redactd Standard, before the false-positive filter | 98.8 | 97.6 | 97.2 | 93.3 | 32.9 | 97.0 | 49.1 |
| redactd Thorough, before the false-positive filter | 98.8 | 97.9 | 97.2 | 95.5 | 27.9 | 97.6 | 43.4 |

### eval_nemotron_fin_structured

| Tool | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | Char R | Char F1 |
|---|---|---|---|---|---|---|---|
| redactd Fast (rules) | 50.7 | 48.3 | 63.9 | 62.3 | 93.5 | 65.6 | 77.1 |
| redactd Standard | 99.8 | 99.8 | 97.4 | 97.1 | 81.0 | 98.8 | 89.0 |
| redactd Thorough | 99.8 | 99.8 | 98.1 | 97.7 | 72.5 | 99.0 | 83.7 |
| Presidio (spaCy lg + recognizers) | 74.3 | 68.7 | 58.7 | 58.1 | 87.0 | 65.3 | 74.6 |
| GLiNER-PII base (knowledgator) | 92.1 | 90.1 | 89.0 | 87.7 | 87.2 | 86.0 | 86.6 |
| OpenMed PII (base) | 98.4 | 97.9 | 95.8 | 94.8 | 91.6 | 97.5 | 94.5 |
| GLiNER multi-PII (urchade) | 88.6 | 88.0 | 84.8 | 84.2 | 77.9 | 81.4 | 79.6 |
| GLiNER bi-large (Gretel) | 68.5 | 67.9 | 27.4 | 26.8 | 99.5 | 49.6 | 66.2 |
| GLiNER-PII (NVIDIA) | 91.1 | 90.6 | 97.7 | 97.4 | 90.8 | 85.4 | 88.0 |
| redactd Standard, before the false-positive filter | 99.8 | 99.8 | 97.4 | 97.1 | 77.7 | 98.8 | 87.0 |
| redactd Thorough, before the false-positive filter | 99.8 | 99.8 | 98.1 | 97.7 | 68.8 | 99.0 | 81.2 |

### eval_gretel_en

| Tool | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | Char R | Char F1 |
|---|---|---|---|---|---|---|---|
| redactd Fast (rules) | 43.6 | 41.0 | 65.6 | 50.0 | 86.2 | 48.0 | 61.7 |
| redactd Standard | 100.0 | 99.2 | 100.0 | 100.0 | 79.5 | 99.7 | 88.4 |
| redactd Thorough | 100.0 | 100.0 | 100.0 | 100.0 | 72.3 | 99.9 | 83.9 |
| Presidio (spaCy lg + recognizers) | 77.9 | 63.8 | 65.6 | 56.2 | 85.6 | 70.8 | 77.5 |
| GLiNER-PII base (knowledgator) | 95.7 | 92.8 | 100.0 | 90.6 | 85.3 | 93.6 | 89.2 |
| OpenMed PII (base) | 91.2 | 86.2 | 100.0 | 90.6 | 86.9 | 90.8 | 88.8 |
| GLiNER multi-PII (urchade) | 90.2 | 89.9 | 96.9 | 87.5 | 75.6 | 88.0 | 81.3 |
| GLiNER bi-large (Gretel) | 83.8 | 83.8 | 93.8 | 93.8 | 99.3 | 79.7 | 88.4 |
| GLiNER-PII (NVIDIA) | 91.8 | 88.3 | 100.0 | 90.6 | 81.9 | 89.9 | 85.7 |
| redactd Standard, before the false-positive filter | 100.0 | 99.2 | 100.0 | 100.0 | 77.8 | 99.7 | 87.4 |
| redactd Thorough, before the false-positive filter | 100.0 | 100.0 | 100.0 | 100.0 | 71.0 | 99.9 | 83.0 |

### eval_nemotron_med

| Tool | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | Char R | Char F1 |
|---|---|---|---|---|---|---|---|
| redactd Fast (rules) | 41.5 | 40.6 | 35.4 | 34.1 | 94.0 | 46.4 | 62.2 |
| redactd Standard | 100.0 | 100.0 | 96.8 | 95.5 | 60.3 | 97.7 | 74.6 |
| redactd Thorough | 100.0 | 100.0 | 96.8 | 95.5 | 53.8 | 97.7 | 69.4 |
| Presidio (spaCy lg + recognizers) | 86.9 | 79.0 | 39.6 | 38.6 | 81.7 | 68.8 | 74.7 |
| GLiNER-PII base (knowledgator) | 86.8 | 86.6 | 85.0 | 80.5 | 70.0 | 81.9 | 75.5 |
| OpenMed PII (base) | 99.7 | 99.7 | 91.4 | 90.9 | 88.5 | 96.1 | 92.2 |
| GLiNER multi-PII (urchade) | 83.0 | 83.0 | 88.6 | 86.8 | 70.9 | 80.0 | 75.1 |
| GLiNER bi-large (Gretel) | 61.8 | 61.3 | 19.1 | 18.6 | 99.4 | 48.6 | 65.3 |
| GLiNER-PII (NVIDIA) | 93.8 | 93.8 | 96.4 | 96.4 | 81.7 | 91.3 | 86.2 |
| redactd Standard, before the false-positive filter | 100.0 | 100.0 | 96.8 | 95.5 | 58.8 | 97.7 | 73.4 |
| redactd Thorough, before the false-positive filter | 100.0 | 100.0 | 96.8 | 95.5 | 52.4 | 97.7 | 68.2 |

