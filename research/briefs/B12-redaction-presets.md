# B12 — How redaction and DLP products expose presets (H8 prep)

**Status:** research only. No product code was changed. I read `apps/web/lib/presets.ts` and `redactd/post.py` to see how presets work today, and ran the shipped pipeline on one synthetic sentence I wrote. No dev or held-out data was used.

## 1. What redactd does today

`apps/web/lib/presets.ts` defines four presets:

| Preset | `excludeTypes` |
|---|---|
| Default | `[]` |
| Share with LLM | `["ORG", "DATE"]` |
| Legal production | `[]` |
| Analytics | `["DATE"]` |

Exclusion is applied per **coarse** type: `redactd/post.py:179` drops a span if `sp.type in o.exclude_types`.

**Finding (checked on my own synthetic sentence):** the date of birth is typed `DATE`, but `bench/taxonomy.py` puts `date_of_birth` in the **direct** tier. So the Share-with-LLM and Analytics presets leave dates of birth in the output. With `exclude_types=["ORG","DATE"]` on a sentence containing "DOB 14/03/1985", the date was not redacted; with `[]` it was.

`ADDRESS` has the same problem: it mixes a direct value (street address, coordinates) with indirect ones (city, postcode, country). A "keep locations" toggle would either leak street addresses or over-redact cities.

This is the main structural issue for H8. Coarse types are the wrong unit for toggles in two places, DATE and ADDRESS.

## 2. How other products let users choose

| Product | Licence | Unit of choice | Built-in groupings / presets | Default | Output choice per category |
|---|---|---|---|---|---|
| **Presidio** 2.2.366 (installed; docs at data-privacy-stack.github.io) | MIT | `entities=[...]` list on `analyze()`. Also `score_threshold` and `allow_list`. | None. A flat list of about 100 entity types (PERSON, LOCATION, DATE_TIME, NRP, EMAIL_ADDRESS, PHONE_NUMBER, CREDIT_CARD, IBAN_CODE, many country IDs, MEDICAL_* types). | All loaded recognisers. Some country recognisers, such as UK_NINO, are not in the default registry. | Anonymizer operator per entity: replace, redact, mask, hash, encrypt, keep, custom. |
| **AWS Comprehend** `DetectPiiEntities` / `RedactionConfig` | Commercial | `PiiEntityTypes` array: about 36 types plus `ALL` | None beyond "universal" vs "country-specific" types in the docs | `ALL` | `MaskMode`: `MASK` (one character) or `REPLACE_WITH_PII_ENTITY_TYPE` |
| **Azure AI Language PII** | Commercial | `piiCategories` list; about 170 categories | The docs group categories under headings **Personal, Financial, Organization, DateTime, Azure-related, Government** (plus Geolocation preview types). These are documentation headings, not API values. | Language default set; `piiCategories` replaces it unless you include `default` | `redactionPolicies`: `characterMask`, `MaskWithEntityType`, `DoNotRedact`. Per-entity `confidenceScoreThreshold` overrides. |
| **Google Cloud Sensitive Data Protection** (DLP) | Commercial | `infoTypes` list | Two kinds. (a) **General infoTypes** that act as groups: `GEOGRAPHIC_DATA`, `DEMOGRAPHIC_DATA`, `FINANCIAL_ID`, `CREDIT_CARD_DATA`, `GOVERNMENT_ID`, `MEDICAL_ID`, `MEDICAL_DATA`, `SECURITY_DATA`, `TECHNICAL_ID`. (b) Category tags: PII / SPII, DEMOGRAPHIC, CREDENTIAL, GOVERNMENT_ID, DOCUMENT; industry FINANCE / HEALTH / TELECOMMUNICATIONS; location. Each infoType also has a **sensitivity score**: 157 HIGH, 117 MODERATE, 9 LOW in the reference table. LOW = DATE, TIME, ORGANIZATION_NAME, URL, US_STATE, DOMAIN_NAME, HTTP_USER_AGENT, BARCODE, WHITEBOARD. | Caller-chosen | Per-infoType transformations (not opened in detail this pass) |
| **Microsoft Purview DLP** | Commercial | Policy templates built from sensitive information types | Template families **Financial, Medical and health, Privacy, Custom**. Region/law templates such as "U.S. PII Data" (ITIN, SSN, US/UK passport) and its "Enhanced" variant, which adds All Full Names and U.S. Physical Addresses. Also "GDPR" (EU IDs) and "U.S. State Breach Notification Laws". | The default Office 365 policy detects **credit card numbers only** | Actions (block, notify), not text replacement |
| **Private AI** (now "Limina"; docs.getlimina.ai) | Commercial | `entity_types` selectors: `ENABLE` / `DISABLE`, combinable | **Regulation presets**: `GDPR`, `GDPR_SENSITIVE`, `HIPAA_SAFE_HARBOR`, `CPRA`, `QUEBEC_PRIVACY_ACT`, `APPI`, `APPI_SENSITIVE`. **Topic presets**: `PCI` (only BANK_ACCOUNT, CREDIT_CARD, CREDIT_CARD_EXPIRATION, CVV, ROUTING_NUMBER), `HEALTH_INFORMATION`, `CCI` (corporate confidential). Entity types are hierarchical, e.g. `LOCATION` → `LOCATION_ADDRESS_STREET`, `LOCATION_CITY`, `LOCATION_ZIP`. | All non-beta types | Redact (marker), mask, or synthetic replacement |
| **Tonic Textual** | Commercial | Per entity type, per dataset | None named. About 40 built-in types (NAME_GIVEN, NAME_FAMILY, DOB, LOCATION_ADDRESS, LOCATION_CITY, LOCATION_ZIP, US_SSN, CREDIT_CARD, CVV, ACCOUNT_NUMBER, IBAN_CODE, ORGANIZATION, OCCUPATION, MONEY …). | **Redact** for most types. **Ignore by default:** Event, Gender Identifier, Law, Location Complete Address, Location Country, Numeric Value, Occupation, Product. | Three options per type: **Synthesize** (consistent fake value), **Redact** (consistent token such as `NAME_GIVEN_12m5s`), **Ignore** |

Adobe Acrobat's "Find text → Patterns" redaction is a commonly cited consumer example, but helpx.adobe.com returned 403, so it is **not verified** and not used here.

## 3. Patterns worth copying

1. **Separate "what to find" from "how to replace".** Every product except Purview has these as two independent axes: AWS MaskMode, Azure redactionPolicies, Presidio operators, Tonic Synthesize/Redact/Ignore. redactd already does this: a preset is a style plus options.
2. **Groups are named by purpose, not by detector.** Private AI's PCI and HIPAA_SAFE_HARBOR, Purview's Financial / Medical / Privacy, Google's FINANCIAL_ID and GEOGRAPHIC_DATA. A user picks "financial identifiers", not "FIN_ID".
3. **Groups are hierarchical, and the leaves are fine-grained where direct and indirect values mix.** Private AI splits LOCATION into street, city, zip, state and country, and keeps DOB separate from DATE. Tonic has DOB vs DATE_TIME, and LOCATION_ADDRESS vs LOCATION_CITY vs LOCATION_COUNTRY. Google has DATE_OF_BIRTH (MODERATE) separate from DATE (LOW). **No product puts date of birth under a toggle labelled "dates".**
4. **Defaults lean towards over-redaction, with a few low-value types off.** Tonic ignores Occupation, Country, Gender and Event by default. Google rates DATE, TIME and ORGANIZATION_NAME LOW. These are the same kinds of types redactd's "Share with LLM" keeps.
5. **Narrow presets say what they leave out.** Private AI notes that PCI excludes NAME and ACCOUNT_NUMBER even though PCI DSS covers cardholder names, and tells users to add them. A "Financial identifiers only" preset should state the same.

## 4. Mapping onto redactd types (`redactd/coarse.py`)

Sub-types are redactd's existing fine labels. The two splits needed are in bold.

| User-facing group | Vendor analogues | redactd coarse type → fine labels | Tier |
|---|---|---|---|
| Names | PERSON, NAME, NAME_GIVEN/FAMILY | NAME | direct |
| Contact details | EMAIL, PHONE, URL | CONTACT | direct |
| **Street address and coordinates** | LOCATION_ADDRESS(_STREET), STREET_ADDRESS | ADDRESS → street_address, coordinate, local_latlng | direct |
| **Place (city, region, postcode, country)** | LOCATION_CITY/STATE/ZIP/COUNTRY, US_STATE | ADDRESS → city, county, state, postcode, country | indirect |
| Government IDs | GOVERNMENT_ID, US_SSN, PASSPORT, DRIVER_ID, UK_NINO | GOV_ID | direct |
| Financial identifiers | FINANCIAL_ID, CREDIT_CARD_DATA, PCI | FIN_ID | direct |
| Passwords and keys | SECURITY_DATA, PASSWORD, AWS_*_KEY | SECRET | direct |
| Device and network | TECHNICAL_ID, IP_ADDRESS, MAC_ADDRESS | NETWORK | direct |
| **Date of birth** | DOB, DATE_OF_BIRTH | DATE → date_of_birth | direct |
| **Other dates and times** | DATE_TIME, DATE (LOW) | DATE → date, time, date_time | indirect |
| Organisations | ORGANIZATION, ORGANIZATION_NAME (LOW) | ORG | indirect |
| Personal characteristics | DEMOGRAPHIC_DATA, NRP, GDPR_SENSITIVE | DEMOGRAPHIC | indirect |
| Health | MEDICAL_DATA, HEALTH_INFORMATION | HEALTH | indirect |

Everything else maps one to one. Two notes:

- MEDICAL_ID-style values (MRN, health-plan number) are already GOV_ID in redactd, so a "health" toggle off does not expose them. That matches Google's split of MEDICAL_ID from MEDICAL_DATA.
- The B10 taxonomy conflict (bank BIC, routing number, employer EIN as FIN_ID / GOV_ID direct) also affects any "Financial identifiers" preset. Its scope should follow the owner's decision.

## 5. Suggested preset set for H8

These are taken from the ledger wording plus the vendor patterns. Every preset keeps the **direct** fine labels unless it is explicitly narrower, and says so in its summary.

| Preset | Redacts | Keeps | Vendor precedent |
|---|---|---|---|
| Everything (today's Default) | all | public bodies, reporting periods (existing allow-lists) | Comprehend `ALL`, Private AI default |
| People only | NAME, CONTACT, street address and coordinates, GOV_ID, date of birth, NETWORK, SECRET | ORG, places, other dates, FIN_ID (stated) | Purview "U.S. PII Data Enhanced" (names + addresses + IDs) |
| Financial identifiers only | FIN_ID (+ GOV_ID tax ids if the owner agrees) | everything else (stated, like Private AI's PCI note) | Private AI PCI, Purview Financial, Google FINANCIAL_ID + CREDIT_CARD_DATA |
| Share with LLM (existing) | all direct, including date of birth | ORG, other dates, places | Tonic's default Ignore set, Google LOW types |
| Custom | per group from the section 4 table, as toggles | — | Tonic per-type handling, Private AI ENABLE/DISABLE |

**Measuring H8** (ledger: "per-preset recall meets targets"):

1. For each preset, compute direct recall over the gold spans whose fine label the preset is meant to redact.
2. Add a "leak" count: gold **direct** spans the preset leaves visible that it did **not** declare it keeps. This catches the date-of-birth case.
3. Use `bench/score.py` with gold filtered by fine label. A preset that cannot be scored this way is too coarse.

The fix the date-of-birth finding implies is a policy change (exclusion by fine label, or a DOB/street sub-type). It needs the owner's approval under "recall first", because today's Share-with-LLM and Analytics presets already leave a direct value in the output. I have not changed anything.

## Sources opened

- Presidio analyzer and anonymizer 2.2.366, installed wheels: `analyzer_engine.analyze()` parameters, anonymizer `operators/`, licence MIT in wheel metadata. Supported entities: https://data-privacy-stack.github.io/presidio/supported_entities/
- AWS Comprehend: https://docs.aws.amazon.com/comprehend/latest/dg/how-pii.html and https://docs.aws.amazon.com/comprehend/latest/APIReference/API_RedactionConfig.html
- Azure AI Language PII:
  - entity categories: https://learn.microsoft.com/en-us/azure/ai-services/language-service/personally-identifiable-information/concepts/entity-categories
  - redact how-to: https://learn.microsoft.com/en-us/azure/ai-services/language-service/personally-identifiable-information/how-to/redact-text-pii
- Google Cloud SDP infoTypes reference, including the sensitivity table: https://cloud.google.com/sensitive-data-protection/docs/infotypes-reference
- Microsoft Purview DLP policy reference (templates, default policies): https://learn.microsoft.com/en-us/purview/dlp-policy-reference
- Private AI / Limina:
  - supported entity types and groupings: https://docs.private-ai.com/entities/
  - entity selectors and presets: https://docs.getlimina.ai/configuration-and-operations/entity-detection-and-redaction/customizing-detection.md
- Tonic Textual:
  - built-in types: https://docs.tonic.ai/textual/entity-types/built-in-entity-types.md
  - handling options: https://docs.tonic.ai/textual/dataset-configure-redaction/textual-datasets-select-handling-type.md
- Not verified: Adobe Acrobat pattern redaction (helpx.adobe.com returned 403). Google per-infoType transformations were not opened in detail.
