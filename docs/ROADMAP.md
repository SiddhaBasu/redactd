# Roadmap

## Built
**Review and over-redaction.** Hover, tap or focus a placeholder to see the original (switch off for screen sharing);
"Never redact this" and "Always redact this"; a "Check these" list of doubtful findings with "Keep all visible";
Careful / Balanced / Light; findings grouped by value with checkboxes.

**Confidence in the result.** Page view for PDFs and pictures with boxes to toggle, draw and remove; "The method" on the
front page, with its limits; paste an AI reply back to restore names; a redaction record with reasons and a SHA-256.

**Reach.** Screenshots and scanned PDFs (beta); the extension's opt-in warning before sending on chat sites.

## Not built
| Item | Why | What it needs |
|---|---|---|
| Retrain the model on its false alarms | In progress (R4 in `research/LEDGER.md`). The small model trains on CPU in a few hours; a GPU is only needed for bigger models or much more data | `python bench/clean_distill.py`, then `DATA=train_distill_clean python bench/train_deberta.py`, then dev and held-out reports |
| Phone photos | Tesseract reads none of a poor one | A second OCR engine and a real test set (`IMAGE_REDACTION.md`) |
| Team features (shared lists, accounts, admin) | Needs decisions on who pays, sign-in and what is stored | Owner's decisions first |
| Extension in the store; five-person usability test | Needs the owner | `TODO.md`, `USABILITY_TEST.md` |

## Why "Balanced" hides what it does
The small model's findings that no rule supports are dropped below a score of 0.65. Measured on the browser policy,
direct identifiers found / indirect found / share of findings with nothing labelled under them (missed direct count):

| Setting | Dev sets (80 docs) | Held out |
|---|---|---|
| Careful (no cut) | 99.86 / 98.85 / 25.7% (6) | 99.58 / 99.06 / 41.7% (5) |
| **Balanced (0.65)** | 99.86 / 98.09 / 21.1% (6) | 99.58 / 98.59 / 34.2% (5) |
| 0.80 | 99.76 / 97.49 / 18.3% (10) | 99.16 / 98.36 / 30.3% (10) |
| 0.65 and keep doubtful | 99.62 / 95.86 / 16.9% (16) | 99.41 / 93.90 / 27.9% (7) |

The "nothing labelled" share overstates false alarms, because some of those are real data the sets do not label.
Keeping doubtful findings visible by default loses real identifiers, so only Light does it; elsewhere they are listed
for the person to decide. Bulk redaction has no review step, so it never keeps them.
