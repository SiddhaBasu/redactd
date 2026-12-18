# redactd vs other PII detectors

100 documents per held-out set (none used for tuning). Recall: share of gold entities with at least 50% of
their characters redacted (direct identifiers / indirect identifiers). Precision, recall and F1 are per
character. Speed: ms per 1,000 characters on 2 CPU threads. hard20: 20 hand-written adversarial cases
(seen during development, so not a held-out number).

| Tool | Direct recall | Indirect recall | Char precision | Char recall | Char F1 | ms / 1k chars | hard20 caught (higher better) | hard20 traps wrongly redacted (lower better) |
|---|---|---|---|---|---|---|---|---|
| Presidio (spaCy lg + recognizers) | 76.1 | 45.9 | 73.2 | 62.6 | 67.1 | 37 | 69/119 | 12/63 |
| redactd Fast (rules) | 45.0 | 54.9 | 80.8 | 53.1 | 63.0 | 2 | 50/119 | 2/63 |
| redactd Standard | 99.7 | 97.3 | 61.8 | 98.3 | 74.2 | 115 | 117/119 | 46/63 |
| redactd Thorough | 99.7 | 97.6 | 55.0 | 98.5 | 69.0 | 665 | 117/119 | 46/63 |
| GLiNER-PII base (knowledgator) | 89.7 | 87.4 | 71.1 | 84.9 | 76.5 | 751 | 102/119 | 37/63 |

Recall columns pool all four sets (weighted by entity count); precision/recall/F1/speed are the mean of the four.

## Per set

### eval_gretel_fin_holdout

| Tool | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | Char R | Char F1 |
|---|---|---|---|---|---|---|---|
| Presidio (spaCy lg + recognizers) | 58.3 | 45.6 | 27.9 | 25.7 | 38.5 | 45.3 | 41.6 |
| redactd Fast (rules) | 42.0 | 39.6 | 61.5 | 56.4 | 49.6 | 52.5 | 51.0 |
| redactd Standard | 98.8 | 97.6 | 97.2 | 93.3 | 32.9 | 97.0 | 49.1 |
| redactd Thorough | 98.8 | 97.9 | 97.2 | 95.5 | 27.9 | 97.6 | 43.4 |
| GLiNER-PII base (knowledgator) | 83.8 | 68.2 | 85.5 | 79.3 | 41.9 | 78.2 | 54.6 |

### eval_nemotron_fin_structured

| Tool | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | Char R | Char F1 |
|---|---|---|---|---|---|---|---|
| Presidio (spaCy lg + recognizers) | 74.3 | 68.7 | 58.7 | 58.1 | 87.0 | 65.3 | 74.6 |
| redactd Fast (rules) | 50.7 | 48.3 | 63.9 | 62.3 | 93.5 | 65.6 | 77.1 |
| redactd Standard | 99.8 | 99.8 | 97.4 | 97.1 | 77.7 | 98.8 | 87.0 |
| redactd Thorough | 99.8 | 99.8 | 98.1 | 97.7 | 68.8 | 99.0 | 81.2 |
| GLiNER-PII base (knowledgator) | 92.1 | 90.1 | 89.0 | 87.7 | 87.2 | 86.0 | 86.6 |

### eval_gretel_en

| Tool | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | Char R | Char F1 |
|---|---|---|---|---|---|---|---|
| Presidio (spaCy lg + recognizers) | 77.9 | 63.8 | 65.6 | 56.2 | 85.6 | 70.8 | 77.5 |
| redactd Fast (rules) | 43.6 | 41.0 | 65.6 | 50.0 | 86.2 | 48.0 | 61.7 |
| redactd Standard | 100.0 | 99.2 | 100.0 | 100.0 | 77.8 | 99.7 | 87.4 |
| redactd Thorough | 100.0 | 100.0 | 100.0 | 100.0 | 71.0 | 99.9 | 83.0 |
| GLiNER-PII base (knowledgator) | 95.7 | 92.8 | 100.0 | 90.6 | 85.3 | 93.6 | 89.2 |

### eval_nemotron_med

| Tool | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | Char R | Char F1 |
|---|---|---|---|---|---|---|---|
| Presidio (spaCy lg + recognizers) | 86.9 | 79.0 | 39.6 | 38.6 | 81.7 | 68.8 | 74.7 |
| redactd Fast (rules) | 41.5 | 40.6 | 35.4 | 34.1 | 94.0 | 46.4 | 62.2 |
| redactd Standard | 100.0 | 100.0 | 96.8 | 95.5 | 58.8 | 97.7 | 73.4 |
| redactd Thorough | 100.0 | 100.0 | 96.8 | 95.5 | 52.4 | 97.7 | 68.2 |
| GLiNER-PII base (knowledgator) | 86.8 | 86.6 | 85.0 | 80.5 | 70.0 | 81.9 | 75.5 |

