# Competitors (researched 29 December 2026)

Prices are what the pages or listings said on that day. Check them again before quoting any.

## Products

| Product | Price | What it has that redactd lacks | Source |
|---|---|---|---|
| Redactable | $49 / $99 / $199 a month (50 / 100 / 200 documents); 3 documents free | PDF output, OCR, signatures and logos, batch on Enterprise | https://www.redactable.com/pricing |
| PrivacyScrubber | Free; Pro $15 a month or $110 once; Teams $99 a month | Browser extension, PDF and OCR (paid), 100-file batch (paid) | https://privacyscrubber.com/pricing/ |
| RedactID | Pro $7 a month; Business $29 a month | PDF output, image redaction | https://redactid.io/vs/redactable |
| Redact PDF AI | $50 a month for 1,000 pages; credits from $5; first 5 pages free | PDF output, API and MCP server | https://www.redact-pdf.ai/pricing |
| Caviard.ai | Not stated on the page read | Chrome extension that masks inside ChatGPT | https://caviard.ai/ |
| Anonym.Legal | Extension from EUR 3 a month (listing) | Chrome extension with restore | https://chromewebstore.google.com/detail/egclbfahehgjgelffipepidlikhkmncn |
| CamoText | $59 or $69 once (listings disagree) | Windows and Mac app | https://directory.lawnext.com/products/camotext/pricing/ |

PrivacyScrubber and Caviard.ai also work locally and can show the original values again, so "local" and "reversible"
alone do not set redactd apart.

## Accuracy

Our benchmark (`bench/out/compare.md`): share of direct identifiers (names, IDs, accounts) at least half covered, and
share of highlighted characters that were labelled personal data. Four held-out sets of 100 documents.

| Tool | Found | Precision |
|---|---:|---:|
| redactd Standard | 99.7% | 63.9% |
| OpenMed PII (base) | 95.9% | 80.2% |
| NVIDIA GLiNER-PII | 92.3% | 76.1% |
| Microsoft Presidio | 76.1% | 73.2% |
| redactd Fast | 45.0% | 80.8% |

Limits of this comparison:
* It is our own test on synthetic English data, mostly finance.
* Our model was trained on other documents from the same two dataset families. The other tools were not, which favours us.
* It compares open-source detectors. **No product in the table above was tested.**
* We over-redact more than the best of them.
* The stricter measure on the headline set (at least 90% covered) is 97.8% found, 35.2% precision.

OpenAI Privacy Filter (free, Apache 2.0) reports 98% recall and 94% precision on PII-Masking-300k, a different
benchmark: https://openai.com/index/introducing-openai-privacy-filter/ . We have not run it on ours.

## Position

* Say: free, no sign-up, every finding reviewable, one placeholder per person across many files, restore with a key
  only you hold.
* Do not say "most accurate" or compare accuracy with named products.
* $5 a month is below most of them, but several include PDF output, which we do not.

## Worth taking from them
1. Real PDF output with the text removed (Redactable, RedactID, Redact PDF AI).
2. A browser extension (PrivacyScrubber, Caviard.ai, Anonym.Legal).
3. A one-off or credit price beside the subscription (PrivacyScrubber, CamoText, Redact PDF AI).
4. OCR and image redaction (Redactable, PrivacyScrubber).
