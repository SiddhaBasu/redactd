"""Pattern rules with validators. Pure Python, no ML.

This module is the single source of truth for the rule set. `python -m redactd.rules --export` writes
apps/web/lib/rules.generated.json, which the browser engine (apps/web/lib/rules.ts) executes. CI fails if the
generated file is stale, and tests/test_rule_parity.py asserts both engines return identical spans.

Portability contract (so Python `re` and JS `RegExp` agree character for character):
  * patterns are compiled with re.ASCII here; JS has ASCII \\w \\d \\b natively and rules.ts rewrites \\s to the
    ASCII whitespace set
  * both engines match against text + "\\n", so "end of text" is written as \\n
  * no inline flags, no `$`/`^`, no \\Z, no \\S inside a character class, no possessive/atomic groups, no named groups, no \\p{..}
  * flags are only "" or "i"; at most one capture group, whose span is the finding
  * every quantifier over a group is bounded, to keep matching linear in practice (see tests/test_redos.py)
"""
from __future__ import annotations
import json, os, re, sys

# ---------------------------------------------------------------- validators (mirrored in rules.ts)
def luhn(v: str) -> bool:
    d = [int(c) for c in v if c.isascii() and c.isdigit()]
    if not 13 <= len(d) <= 19: return False
    s = 0
    for i, x in enumerate(reversed(d)):
        if i % 2: x = x * 2 - 9 if x > 4 else x * 2
        s += x
    return s % 10 == 0

def aba(v: str) -> bool:
    if len(v) != 9 or not (v.isascii() and v.isdigit()): return False
    d = [int(c) for c in v]
    return (3 * (d[0] + d[3] + d[6]) + 7 * (d[1] + d[4] + d[7]) + (d[2] + d[5] + d[8])) % 10 == 0

def iban_ok(v: str) -> bool:
    s = re.sub(r"[ \-]", "", v).upper()
    if not 15 <= len(s) <= 34 or not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]+", s): return False
    r = s[4:] + s[:4]
    return int("".join(str(int(c, 36)) for c in r)) % 97 == 1

def has_digit(v: str) -> bool:
    return any(c.isascii() and c.isdigit() for c in v)

def org_shape(v: str) -> bool:
    """Two or more words, or a single all-caps token (ACME BANK is caught by the caps alternative)."""
    return len([w for w in re.split(r"[ \t\n\r\f\v]+", v) if w]) >= 2 or (v.upper() == v and v.lower() != v)

IBAN_COUNTRIES = frozenset("AD AE AL AT AZ BA BE BG BH BR BY CH CR CY CZ DE DK DO EE EG ES FI FO FR GB GE GI GL GR GT HR HU IE IL IQ IS IT JO KW KZ LB LC LI LT LU LV "
                           "MC MD ME MK MR MT MU NL NO PK PL PS PT QA RO RS SA SC SE SI SK SM ST SV TL TN TR UA VA VG XK".split())

def iban_prefix(v: str):
    """IBAN written with odd spacing, hyphens, a line break or in lower case. The pattern over-matches into the
    following words, so return the length of the longest prefix (cut where a group ends) that passes mod-97."""
    if v[:2].upper() not in IBAN_COUNTRIES: return False
    n = len(v)
    for end in range(n, 14, -1):
        if end < n and (v[end] not in " -\n" or v[end - 1] in " -\n"): continue     # only cut at the end of a group
        p = v[:end]
        if p.upper() != p and p.lower() != p: continue                              # all upper or all lower, never mixed
        if iban_ok(p.replace("\n", "")): return end
    return False

def digit_count(lo: int, hi: int):
    return lambda v: lo <= sum(1 for c in v if "0" <= c <= "9") <= hi

def masked_iban(v: str) -> bool:
    return any(c in "*\u2022" for c in v) and has_digit(v)

def coords(v: str) -> bool:
    """Two decimals in latitude/longitude range. Needs 6+ decimal places somewhere, a hemisphere letter, or a sign:
    plain 4-5 decimal pairs are usually FX rates."""
    nums = re.findall(r"[-+]?\d{1,3}\.\d+", v)
    if len(nums) != 2 or abs(float(nums[0])) > 90 or abs(float(nums[1])) > 180: return False
    return any(len(x.split(".")[1]) >= 6 for x in nums) or any(c in "NSEW" for c in v) or "-" in v

_SCHEMA_URL = re.compile(r"(?:https?://)?(?:www\.)?(?:w3\.org|xbrl\.org|fpml\.org|iso20022\.org|iso\.org|purl\.org|xmlsoap\.org|"
                         r"schemas\.[a-z0-9.-]+|xmlns\.[a-z0-9.-]+|openxmlformats\.org|json-schema\.org|ietf\.org)(?:[/:?#]|\n)", re.ASCII | re.IGNORECASE)
def personal_url(v: str) -> bool:
    """XML namespace and schema URLs (w3.org, xbrl.org, fpml.org ...) are boilerplate, not contact details."""
    return _SCHEMA_URL.match(v + "\n") is None

def mixed_alnum(v: str) -> bool:
    """A long token is only key-like if it mixes letters and digits (32 digits in a row is a record, not a key)."""
    return has_digit(v) and any(("a" <= c <= "z") or ("A" <= c <= "Z") for c in v)

def npi_ok(v: str) -> bool:
    """US National Provider Identifier: 10 digits, Luhn check over the "80840" prefix + the NPI."""
    d = "".join(c for c in v if c.isdigit())
    return len(d) == 10 and luhn("80840" + d)

def dea_ok(v: str) -> bool:
    """US DEA registration number: 2 letters + 7 digits; (d1+d3+d5) + 2*(d2+d4+d6) ends in d7."""
    if len(v) != 9 or not v[2:].isdigit(): return False
    d = [int(c) for c in v[2:]]
    return (d[0] + d[2] + d[4] + 2 * (d[1] + d[3] + d[5])) % 10 == d[6]

def nhs_ok(v: str) -> bool:
    """UK NHS number: 10 digits, mod-11 check digit."""
    d = [int(c) for c in v if c.isdigit()]
    if len(d) != 10: return False
    c = 11 - sum(x * w for x, w in zip(d[:9], range(10, 1, -1))) % 11
    return (0 if c == 11 else c) == d[9] and c != 10

VALIDATORS = {"npi": npi_ok, "dea": dea_ok, "nhs": nhs_ok, "coords": coords, "personal_url": personal_url, "mixed_alnum": mixed_alnum, "luhn": luhn, "aba": aba, "iban": iban_ok, "iban_prefix": iban_prefix, "has_digit": has_digit, "org_shape": org_shape,
              "masked_iban": masked_iban, "digits_8_15": digit_count(8, 15), "digits_9_15": digit_count(9, 15), "digits_9_11": digit_count(9, 11)}

# ---------------------------------------------------------------- rule table
MONTH = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
ORG_SUFFIX = (r"Bank|Bancorp|Banking|Credit Union|Savings|Trust|Insurance(?: Company)?|Assurance|Capital|Partners|"
              r"Holdings?|Group|Fund|Funds|Investments?|Securities|Financial|Finance|Asset Management|Advisors|"
              r"Inc\.?|Incorporated|LLC|L\.L\.C\.|Ltd\.?|Limited|PLC|plc|Corp\.?|Corporation|Co\.|Company|GmbH|AG|S\.A\.|N\.V\.|LLP|LP|"
              r"Institute|University|College|Hospital|Clinic|Physical Therapy|Healthcare")

# USPS street suffix names (the common ones) plus UK/EU forms.
STREET_SUFFIX = ("St|Street|Streets|Ave|Avenue|Rd|Road|Roads|Blvd|Boulevard|Ln|Lane|Dr|Drive|Ct|Court|Way|Ways|Pl|Place|Ter|Terrace|Pkwy|Parkway|"
                 "Cir|Circle|Hwy|Highway|Sq|Square|Squares|Alley|Bridge|Brook|Bypass|Canyon|Causeway|Center|Centre|Cliff|Cliffs|Close|Common|Corner|"
                 "Cove|Creek|Crescent|Crest|Crossing|Crossroad|Curve|Dale|Divide|Estate|Estates|Expressway|Extension|Falls|Ferry|Field|Fields|Flat|"
                 "Flats|Ford|Forest|Forge|Forges|Fork|Forks|Fort|Freeway|Garden|Gardens|Gateway|Glen|Green|Grove|Harbor|Harbour|Haven|Heights|Hill|"
                 "Hills|Hollow|Inlet|Island|Islands|Isle|Junction|Key|Keys|Knoll|Knolls|Lake|Lakes|Landing|Light|Lights|Lodge|Loop|Mall|Manor|Manors|"
                 "Meadow|Meadows|Mews|Mill|Mills|Mission|Motorway|Mount|Mountain|Neck|Orchard|Oval|Overpass|Park|Parks|Pass|Passage|Path|Pike|Pine|"
                 "Pines|Plain|Plains|Plaza|Point|Points|Port|Ports|Prairie|Ramp|Ranch|Rapids|Rest|Ridge|Ridges|Rise|River|Route|Row|Run|Shoal|Shoals|"
                 "Shore|Shores|Skyway|Spring|Springs|Spur|Spurs|Station|Stravenue|Stream|Summit|Throughway|Trace|Track|Trafficway|Trail|Tunnel|"
                 "Turnpike|Underpass|Union|Unions|Valley|Valleys|Via|Viaduct|View|Views|Village|Villages|Ville|Vista|Walk|Walks|Wall|Well|Wells")
# What may follow a street on the same line: up to four ", City" / ", ST 12345" / ", 12345" / ", SW1A 2DZ" / ", M5G 1M6" parts.
ADDR_TAIL = (r"(?:, ?(?:\d{5}(?:-\d{4})?|[A-Z]{1,2}\d[A-Z\d]? ?\d[A-Z]{2}|[A-Z]\d[A-Z] ?\d[A-Z]\d|"
             r"[A-Z]{2,3}(?: (?:\d{5}(?:-\d{4})?|[A-Z]\d[A-Z] ?\d[A-Z]\d))?|"
             r"[A-Z][A-Za-z.'-]+(?: [A-Z][A-Za-z.'-]+){0,2}(?: \d{5}(?:-\d{4})?)?)\b){0,4}")

# A word inside an organisation name: initials ("J.P."), "St.", or a capitalised word whose dots are internal only,
# so a name never runs across a sentence end ("... Responsibilities. The Company").
ORG_TOKEN = r"(?:(?:[A-Z]\.){1,4}(?=\s)|(?:St|Mt|Ft)\.(?=\s)|[A-Z](?:[\w&'-]|\.(?=\w)){0,40})"
# Capitalised sentence openers and headings that are not the first word of a name.
ORG_NOT_FIRST = (r"(?!(?:To|In|For|Of|On|At|By|From|With|And|Or|As|If|Dear|Re|Subject|Introducing|Exclusion|Between|Under|Per|Our|Your|This|That|"
                 r"These|Any|All|Each|No|Not|Please|See|Section|Article|Schedule|Exhibit|Appendix|Whereas|When|Where|While|After|Before|Position)\s)")

def R(id, type, pattern, why, flags="", validator=None):
    return {"id": id, "type": type, "pattern": pattern, "flags": flags, "validator": validator, "why": why}

# Obfuscated emails: "name (at) firm.com", "name[at]firm[dot]io", "NAME AT FIRM.NET", "name at firm dot net".
# A bare " at " is common English ("arrived at Amazon.com"), so it counts only with a spelled-out " dot " or an
# all-caps " AT "; the bracketed (at) / [at] forms take either kind of dot. The address must end in a known TLD.
_TLDS = "com|net|org|io|co|uk|us|ca|au|de|fr|nl|eu|ch|se|no|dk|ie|in|sg|jp|nz|za|es|it|be|at|edu|gov|info|biz|ai|app|dev|me|tv"
TLD = "(?:" + _TLDS + "|" + _TLDS.upper() + ")"
SPELLED_DOT = r"(?:\s(?:dot|DOT)\s|\s?[\[(](?:dot|DOT)[\])]\s?)"
ANY_DOT = rf"(?:\.|{SPELLED_DOT})"
EMAIL_LOCAL = rf"(?<![\w.+-])[\w+-]{{1,64}}(?:{ANY_DOT}[\w+-]{{1,64}}){{0,3}}"
EMAIL_LABEL = r"[\w-]{1,63}"
# Function words that end up as the local part or host in prose ("look at this dot com bubble").
EMAIL_STOP = r"(?:this|that|these|those|it|the|a|an|them|him|her|us|me|you|home|work|least|most|all|once|first|last|one|which|what)\s"
# Action-item owners in meeting notes ("  C.M.: draft budget", "- TB: follow up ..."): initials before a colon at the
# start of a line, followed by an action verb so headings such as "RE:" or "SSN:" are not taken as names.
ACTION_VERBS = ("draft|send|check|follow up|review|share|update|book|chase|confirm|prepare|schedule|own|investigate|fix|"
                "write|circulate|finalise|finalize|submit|set up|organise|organize|sign|approve|call|email|ping|reply|draft up")

# Court and tribunal references ("application no. 36244/06"). Without a keyword only 4-6 digits before the slash count,
# and never a year, so "2024/25" and a blood pressure of 120/80 are left alone.
CASE_NO = r"\d{1,6}/(?:\d{4}|\d{2})"
# Amounts, durations and ages: hidden only where the options ask (Options.amounts, the Legal mode); see post.py.
_CUR = "GBP|USD|EUR|CHF|SEK|NOK|DKK|PLN|TRY|RUB|CAD|AUD|INR|JPY"
_NUM = r"\d(?:[\d,.]*\d)?"
_MAG = r"(?:\s?(?:million|billion|thousand|bn|m|k)\b)?"
_WORDS = "one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fifteen|eighteen|twenty|thirty"

RULES = [
    R("case_number", "GOV_ID", rf"\b(?:applications?|case|appeal|complaint|petition|docket|nos?\.)(?:\s{{0,2}}(?:nos?\.?|numbers?))?\s{{0,3}}[:#]?\s{{0,3}}({CASE_NO})(?![\w/])", "case or application number", flags="i"),
    R("case_number_long", "GOV_ID", r"(?<![\w/.-])(?!(?:19|20)\d\d/)\d{4,6}/\d{2}(?![\w/-])", "case or application number"),
    R("amount_money", "DEMOGRAPHIC", rf"(?:[£$€]|\b(?:{_CUR})\b)\s?{_NUM}{_MAG}|\b{_NUM}{_MAG}\s(?:{_CUR}|pounds(?: sterling)?|euros?|dollars|kronor|francs)\b", "sum of money"),
    R("amount_duration", "DATE", rf"\b(?:\d{{1,3}}|{_WORDS})[ -](?:years?|months?|weeks?|days?)\b|\baged? \d{{1,3}}\b", "length of time or age", flags="i"),
    R("email", "CONTACT", r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){1,8}", "email address pattern"),
    R("email_obfuscated", "CONTACT",
      rf"{EMAIL_LOCAL}\s?[\[(](?:at|AT)[\])]\s?{EMAIL_LABEL}(?:{ANY_DOT}{EMAIL_LABEL}){{0,3}}{ANY_DOT}{TLD}\b"
      rf"|(?<![\w.+-])(?!{EMAIL_STOP}){EMAIL_LOCAL}\s(?:at|AT)\s(?!{EMAIL_STOP}){EMAIL_LABEL}(?:{ANY_DOT}{EMAIL_LABEL}){{0,3}}{SPELLED_DOT}{TLD}\b"
      rf"|{EMAIL_LOCAL}\sAT\s{EMAIL_LABEL}(?:\.{EMAIL_LABEL}){{0,3}}\.{TLD}\b",
      "email address written to dodge filters (name (at) firm dot com)"),
    R("ssn_wrapped", "GOV_ID", r"\b\d{3}-\d{2}\n-?\d{4}\b|\b\d{3}-?\n\d{2}-\d{4}\b|\b\d{3}-\d{2}-\n\d{4}\b", "US social security number broken across a line"),
    # NI-shaped codes are common (order refs, bay and lot codes), so a table cell or an NI cue must come first.
    R("uk_nino", "GOV_ID", r"(?:\|[ \t]{1,4}|\b(?:NI|NINO|N\.I\.|National Insurance)[ \t]{0,2}(?:(?:number|no\.?|#)[ \t]{0,2})?[:#(]?[ \t]{0,2})"
      r"(\b(?!BG|GB|NK|KN|TN|NT|ZZ)[A-CEGHJ-PR-TW-Z][A-CEGHJ-NPR-TW-Z](?:[ \n]?\d){6}[ \n]?[A-D]\b)", "UK National Insurance number in a table cell or after an NI cue"),
    # Spaced digit runs are also scores, counts and 0/1 rows, so a phone cue must come first.
    R("phone_spaced", "CONTACT", r"(?:\b(?:cell|mobile|phone|tel|call(?: me)?|callback|call back|voicemail|dial|ring|text|whatsapp|reach me|contact|number|no\.?)\b[^\n\d]{0,20}|\bon )"
      r"(\d(?: \d){9,11})(?!\w)(?![.,]\d)(?! \d)", "phone number typed digit by digit after a phone cue"),
    R("chat_handle", "NAME", r"(?<![\w:])\d{1,2}:\d{2}(?::\d{2})?\s(?!(?:am|pm)\b)([a-z][a-z0-9_-]{1,30}(?:\.[a-z0-9_-]{1,30}){0,2})(?=: )", "chat user name after a message timestamp"),
    R("action_owner", "NAME", rf"\n[ \t]{{0,8}}(?:[-*\u2022][ \t]{{1,3}})?((?:[A-Z]\.){{2,3}}|[A-Z]{{2,3}})(?=:\s(?:{ACTION_VERBS})\b)", "initials of an action-item owner in meeting notes"),
    R("signoff_name", "NAME", r"\n(?:> ?){0,4}((?:[A-Z]\.){1,3}[A-Z]?|[A-Z]{2,3}|[A-Z][a-z]{1,15})\n(?:> ?){0,4}(?:\n(?:> ?){0,4})?(?:Sent from my |From: |On [A-Z][a-z]{2} )", "sign-off name or initials above 'Sent from my ...' or a quoted reply header"),
    R("cvv_after_expiry", "SECRET", r"\b(?:\d[ -]?){12,18}\d[|,;\t] ?(?:0[1-9]|1[0-2])/\d{2}[|,;\t] ?(\d{3,4})(?=[|,;\t\n])", "card security code after a card number and expiry in a record"),
    R("per_surname_first", "NAME", r"\b(?:Per|per|cc|CC|cc:|with) ([A-Z][a-z'-]{1,30}, [A-Z][a-z'-]{1,30}),", "name written 'Surname, First' after 'per' or 'cc'"),
    R("street_caps", "ADDRESS", rf"\b\d{{1,6}}[A-Z]?\s(?:[A-Z]{{2,20}}\s){{1,4}}(?:{STREET_SUFFIX.upper()})\b", "street address in capitals (scanned statements)"),
    R("listed_surname_first", "NAME", r"(?:\|[ \t]|\b(?:To|From|Cc|Bcc|Employee|Manager|Name|Attendees|Reviewer|Approver)\s?:[ \t]{1,4})([A-Z][a-z'-]{1,30}, [A-Z][a-z'-]{1,30})(?=[ \t]{0,40}(?:\||\(|\n))", "name written 'Surname, First' in a table cell or after a To:/Employee: field"),
    R("url", "CONTACT", r"\bhttps?://[^\s<>\"')]+|\bwww\.[^\s<>\"')]+", "URL pattern", validator="personal_url"),
    R("ipv4", "NETWORK", r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b", "IPv4 address pattern"),
    R("ipv6", "NETWORK", r"\b(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}\b|\b(?:[0-9a-fA-F]{1,4}:){1,7}:(?:[0-9a-fA-F]{1,4}:?){0,6}[0-9a-fA-F]{0,4}\b", "IPv6 address pattern"),
    R("mac", "NETWORK", r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b", "MAC address pattern"),
    R("iban", "FIN_ID", r"\b[A-Za-z]{2}\d{2}(?:(?:[ \-]{1,2}|\n)?[A-Za-z0-9]{1,8}){2,16}", "IBAN with valid mod-97 checksum", validator="iban_prefix"),
    # --- masked / partial identifiers (B3). masked_ssn must precede masked_card: equal-length ties go to the first rule.
    R("masked_ssn", "GOV_ID", r"(?<![\w*#\u2022])[*xX#\u2022]{3}-[*xX#\u2022]{2}-\d{4}\b", "masked social security number (last 4 visible)"),
    R("masked_iban", "FIN_ID", r"\b[A-Z]{2}\d{2}(?:[ \-]?[A-Z0-9*\u2022]{4}){2,7}(?:[ \-]?[A-Z0-9]{1,4})?(?![\w*])", "partially masked IBAN", validator="masked_iban"),
    R("masked_card", "FIN_ID", r"(?<![\w*#\u2022])[*xX#\u2022]{2,19}(?:[ \-][*xX#\u2022]{2,6}){0,4}[ \-]?\d{4}\b", "masked card or account number (last 4 visible)"),
    R("masked_last4", "FIN_ID", r"(?<!year )(?<!period )(?<!quarter )(?<!month )(?<!week )(?<!term )(?:ending(?: in| with)?|ends in|last (?:four|4)(?: digits)?(?: of [a-z ]{1,30}?)?(?: are| is)?)[: ]\s?#?(\d{4})\b(?![.,]\d)",
      "last four digits after 'ending' / 'last four'", flags="i"),
    R("card", "FIN_ID", r"\b(?:\d[ -]?){12,18}\d\b", "card number with valid Luhn checksum", validator="luhn"),
    R("aba", "FIN_ID", r"\b\d{9}\b", "US routing number with valid ABA checksum", validator="aba"),
    R("swift_header_bic", "FIN_ID", r"\{[12]:(?:F0[1-3]|[IO]\d{3})([A-Z]{6}[A-Z0-9]{2}[A-Z0-9]{4})", "BIC/LT address in a SWIFT FIN basic or application header block"),
    R("bic", "FIN_ID", r"\b[A-Z]{4}(?:US|GB|DE|FR|CH|IT|ES|NL|CA|AU|JP|SG|HK|IN|BE|IE|LU|SE|NO|DK|AT|PL|BR|MX|CN)[A-Z0-9]{2}(?:[A-Z0-9]{3})?\b", "SWIFT/BIC code pattern"),
    R("fin_keyword", "FIN_ID", r"\b(?:acct|account|a/c|iban|card|routing|aba|customer|member|policy|loan|client)\s*(?:no\.?|number|#|id)?\s*[:#]?\s*([A-Z0-9][A-Z0-9-]{5,})", "identifier after an account/customer keyword", flags="i", validator="has_digit"),
    R("ssn", "GOV_ID", r"\b\d{3}-\d{2}-\d{4}\b", "US social security number pattern"),
    R("gov_keyword", "GOV_ID", r"\b(?:ssn|social security(?: number)?|passport(?: no\.?| number)?|driver'?s? licen[cs]e(?: no\.?| number)?|tax id|tin|ein)\s*[:#]?\s*([A-Z0-9][A-Z0-9-]{4,})", "identifier after an SSN/passport/licence keyword", flags="i", validator="has_digit"),
    # --- health identifiers (always on: keyword-anchored or checksummed)
    R("mrn_keyword", "GOV_ID", r"\b(?:MRN|medical record(?: no\.?| number| #)?|patient (?:id|no\.?|number)|chart (?:no\.?|number|#)|hospital (?:no\.?|number))\s*[:#]?\s*([A-Z0-9][A-Z0-9-]{3,})",
      "identifier after a medical-record keyword (MRN, patient ID, chart number)", flags="i", validator="has_digit"),
    R("health_plan_keyword", "GOV_ID", r"\b(?:member\s*id|subscriber\s*(?:id|no\.?|number)|beneficiary\s*(?:id|no\.?|number)|insurance\s*(?:id|no\.?|number)|group\s*(?:no\.?|number|#)|plan\s*(?:id|no\.?|number)|medicare\s*(?:no\.?|number|#|id)|medicaid\s*(?:no\.?|number|#|id))\s*[:#]?\s*([A-Z0-9][A-Z0-9-]{4,})",
      "identifier after a health-plan keyword (member ID, Medicare number)", flags="i", validator="has_digit"),
    R("npi", "GOV_ID", r"\bNPI(?:\s*(?:no\.?|number|#))?\s*[:#]?\s*(\d{10})\b", "US provider number (NPI) with valid check digit", validator="npi"),
    R("dea", "GOV_ID", r"\b[ABCDEFGHJKLMPRSTUX][A-Z9]\d{7}\b", "US DEA registration number with valid check digit", validator="dea"),
    R("nhs", "GOV_ID", r"\bNHS(?:\s*(?:no\.?|number|#))?\s*[:#]?\s*(\d{3}[ -]?\d{3}[ -]?\d{4})\b", "UK NHS number with valid check digit", validator="nhs"),
    R("blood_type", "HEALTH", r"\bblood\s*(?:type|group)\s*[:-]?\s*((?:AB|A|B|O)(?:\s?[+-]|\s(?:pos|neg)(?:itive)?\b)?)(?![\w+-])", "blood type after 'blood type' / 'blood group'", flags="i"),
    R("phone_us", "CONTACT", r"(?<!\w)(?:\+?\d{1,3}[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]?\d{3}[ .-]?\d{4}(?:\s?(?:x|ext\.?)\s?\d{1,5})?(?!\w)", "phone number pattern"),
    R("phone_intl", "CONTACT", r"(?<![\w+])\+\d{1,3}(?:[ .\-]?\(?\d{1,5}\)?){2,6}(?!\w)", "international phone number pattern", validator="digits_8_15"),
    R("phone_00", "CONTACT", r"(?<![\w.,])00\d{1,3}(?:[ .\-]\d{2,5}){2,5}(?!\w)", "international phone number pattern (00 prefix)", validator="digits_9_15"),
    R("phone_trunk", "CONTACT", r"(?<![\w.,])\(?0\d{1,4}\)?[ \-]\d{3,4}(?:[ \-]?\d{3,6})?(?!\w)(?![.,]\d)", "phone number with trunk prefix (UK/EU/AU style)", validator="digits_9_11"),
    R("date_iso", "DATE", r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:?\d{2})?)?\b", "ISO date pattern"),
    R("date_numeric", "DATE", r"\b\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}\b", "numeric date pattern"),
    R("date_long", "DATE", rf"\b{MONTH}\.? \d{{1,2}}(?:st|nd|rd|th)?,? \d{{4}}\b|\b\d{{1,2}}(?:st|nd|rd|th)? {MONTH}\.?,? \d{{4}}\b", "written date pattern"),
    R("time", "DATE", r"\b\d{1,2}:\d{2}(?::\d{2})?\s?(?:[AaPp]\.?[Mm]\.?)?\b", "time of day pattern"),
    R("street", "ADDRESS", rf"\b\d{{1,6}}[A-Za-z]?,?\s+(?:[A-Z][a-z]+\.?\s){{1,4}}(?:{STREET_SUFFIX})\b\.?(?:,?\s(?:Apt|Suite|Ste|Unit|Floor|Fl|#)\.?\s?#?\w+)?{ADDR_TAIL}",
      "street address pattern (with city / state / postcode that follow)"),
    R("coordinates", "ADDRESS", r"(?<![\w.])[-+]?\d{1,3}\.\d{4,}\s?[NSEW]?(?:,\s?|\s)[-+]?\d{1,3}\.\d{4,}(?:\s?[NSEW]\b)?(?![\w.]*\d)", "latitude / longitude pair", validator="coords"),
    R("uk_postcode", "ADDRESS", r"\b[A-Z]{1,2}\d[A-Z\d]? \d[A-Z]{2}\b", "UK postcode pattern"),
    R("zip", "ADDRESS", r"\b\d{5}(?:-\d{4})?\b(?=\s*[,.\n])", "US ZIP code pattern"),
    R("api_key", "SECRET", r"\b(?:sk|pk|rk|ghp|gho|xox[bap]|AKIA)[-_A-Za-z0-9]{12,}\b|\b[A-Za-z0-9_\-]{32,}\b", "API key / long token pattern", validator="mixed_alnum"),
    R("secret_keyword", "SECRET", r"\b(?:password|passwd|pwd|pin|cvv|cvc)\s*[:=]\s*(\S+)", "value after a password/PIN keyword", flags="i"),
    # --- field-aware rules for structured financial messages (B4)
    R("swift_party_account", "FIN_ID", r":(?:50[AFK]|59[AF]?|5[2-8][AD]):/([A-Z0-9]{5,34})\b", "account in a SWIFT party field (:50K:, :59: …)"),
    R("swift_party_name", "NAME", r":(?:50[FK]|59F?):(?:/[^\n]{1,40}\n)?([^\n:/][^\n]{1,34})", "name line of a SWIFT ordering customer / beneficiary field"),
    R("swift_party_address", "ADDRESS", r":(?:50[FK]|59F?):(?:/[^\n]{1,40}\n)?[^\n:/][^\n]{1,34}\n((?:(?!:\d\d[A-Z]?:|-\})[^\n]{1,35}(?:\n(?=[^:\-\n]))?){1,3})", "address lines of a SWIFT party field"),
    R("swift_account_id", "FIN_ID", r":25P?:([A-Z0-9/]{5,35})", "account identification in SWIFT field :25:"),
    R("swift_remit_party", "NAME", r"/(?:ORDP|BENM|BENE|NAME)/([^/\n]{2,35})", "party name in a SWIFT remittance sub-field (/ORDP/, /BENM/)"),
    R("fix_account", "FIN_ID", r"(?<![0-9A-Za-z])1=([^|\x01\n]{3,40})", "FIX tag 1 (Account)"),
    R("fix_party_name", "NAME", r"(?<![0-9])448=([A-Za-z][A-Za-z.'-]{0,30}(?: [A-Za-z.'-]{1,30}){1,4})(?=[|\x01\n])", "FIX tag 448 (PartyID) holding a name"),
    R("fix_party_id", "FIN_ID", r"(?<![0-9])448=([A-Za-z0-9_-]{0,30}\d[A-Za-z0-9_-]{0,30})", "FIX tag 448 (PartyID)"),
    R("kv_identifier", "FIN_ID", r"\b(?:account|acct|iban|routing|card|customer|member|policy|loan|client)[_ ]?(?:number|num|no|id)?[\"']?\s?[:=]\s?[\"']?([A-Za-z0-9][A-Za-z0-9\-]{4,40})", "value of an account / customer key (JSON, CSV, key=value)", flags="i", validator="has_digit"),
    R("iso20022_name", "NAME", r"<(?:Nm|Name)>([^<\n]{2,70})</", "ISO 20022 <Nm> element"),
    R("iso20022_address", "ADDRESS", r"<(?:StrtNm|TwnNm|AdrLine|PstCd|BldgNb)>([^<\n]{1,70})</", "ISO 20022 postal address element"),
    R("title_name", "NAME", r"\b(?:Mr|Ms|Mrs|Dr|Mx)\.?\s([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)", "name after a title (Mr, Ms, Dr…)"),
    # --- organisations. Alternation order matters: "Bank of X" must come before the generic "... Bank" suffix rule.
    R("org", "ORG",
      rf"\b(?:The\s)?(?:Bank|Banco|Banque|Caisse) (?:of|de|du|des|di) (?:the )?[A-Z][\w]*(?:\s[A-Z][\w]*){{0,3}}"
      rf"|(?<![\w.&'-]){ORG_NOT_FIRST}(?:The\s)?(?:{ORG_TOKEN}\s(?:(?:of|and|&|for|de)\s)?){{0,5}}(?:{ORG_SUFFIX})\b(?:\s(?:of|de)\s(?:the\s)?[A-Z]\w*(?:\s[A-Z]\w*){{0,2}})?(?:,?\s(?:Inc\.?|Ltd\.?|LLC|N\.A\.|PLC))?"
      rf"|\b[A-Z][A-Z&.' -]{{2,40}}\b(?:BANK|INSURANCE COMPANY|LTD\.?|LLC|INC\.?|CORP\.?|PLC)\b",
      "organisation name pattern (bank / company suffix)", validator="org_shape"),
]
WHY = {r["id"]: r["why"] for r in RULES}
RULES_VERSION = __import__("hashlib").sha256(json.dumps(RULES, sort_keys=True).encode()).hexdigest()[:12]

def _compile(r):
    rx = re.compile(r["pattern"], re.ASCII | (re.IGNORECASE if "i" in r["flags"] else 0))
    assert rx.groups <= 1, r["id"]
    return r["id"], r["type"], rx, VALIDATORS.get(r["validator"]) if r["validator"] else None

COMPILED = [_compile(r) for r in RULES]
REFINERS = frozenset(r["id"] for r in RULES if r["validator"] in ("iban_prefix",))   # validators that return a length

def detect_detailed(text: str):
    """All rule matches as (start, end, type, rule_id), in rule-table order."""
    out = []; n = len(text); src = text + "\n"   # sentinel newline: patterns use \n for end of text (no `$`)
    for rid, t, rx, val in COMPILED:
        g = 1 if rx.groups else 0; pos = 0; refiner = rid in REFINERS
        while pos <= n:
            m = rx.search(src, pos)
            if not m: break
            pos = max(m.end(), m.start() + 1)
            s, e = m.span(g)
            if s < 0: continue
            e = min(e, n)
            if e <= s: continue
            if val:
                ok = val(src[s:e])          # False = reject, True = keep, int = keep only that many characters
                if not ok:
                    if refiner: pos = m.start() + 1    # the pattern over-matches; a real value may start inside it
                    continue
                if ok is not True: e = s + ok; pos = max(e, m.start() + 1)
            out.append((s, e, t, rid))
    return out

def detect(text: str):
    """Non-organisation rules as (start, end, type). Kept for the bench detectors."""
    return [(s, e, t) for s, e, t, rid in detect_detailed(text) if t != "ORG"]

def detect_org(text: str):
    return [(s, e, t) for s, e, t, rid in detect_detailed(text) if t == "ORG"]

# ---------------------------------------------------------------- export for the browser engine
SPEC_PATH = os.path.join(os.path.dirname(__file__), "..", "apps", "web", "lib", "rules.generated.json")

def spec() -> dict:
    from . import lexicon as lex
    from .coarse import GROUPS
    from .types import GLINER_LABELS, DIRECT_TYPES
    from .domains import DOMAINS
    return {"_comment": "GENERATED by `python -m redactd.rules --export` from redactd/{rules,lexicon,coarse,types}.py. Do not edit.",
            "version": RULES_VERSION, "rules": RULES, "refiners": sorted(REFINERS), "schema_url_pattern": _SCHEMA_URL.pattern, "iban_countries": sorted(IBAN_COUNTRIES),
            "lexicon": {"org_allowlist": lex.ORG_ALLOWLIST, "public_body_pattern": lex.PUBLIC_BODY_PATTERN,
                        "nonpersonal_date_pattern": lex.NONPERSONAL_DATE_PATTERN, "name_part_stop": lex.NAME_PART_STOP,
                        "common_word_names": lex.COMMON_WORD_NAMES, "thresholds": lex.THRESHOLDS, "solo_thresholds": lex.SOLO_THRESHOLDS,
                        "masked_rule_ids": lex.MASKED_RULE_IDS, "glue_pattern": lex.GLUE_PATTERN,
                        "generic_terms": lex.GENERIC_TERMS, "date_cue_pattern": lex.DATE_CUE_PATTERN, "secret_labels": lex.SECRET_LABELS, "duration_pattern": lex.DURATION_PATTERN},
            "groups": GROUPS, "gliner_labels": GLINER_LABELS, "direct_types": sorted(DIRECT_TYPES), "domains": DOMAINS}

def spec_text() -> str:
    return json.dumps(spec(), indent=1, ensure_ascii=True) + "\n"

if __name__ == "__main__":
    if "--export" in sys.argv:
        with open(SPEC_PATH, "w") as f: f.write(spec_text())
        print("wrote", os.path.normpath(SPEC_PATH))
    elif "--check" in sys.argv:
        if open(SPEC_PATH).read() != spec_text():
            raise SystemExit("apps/web/lib/rules.generated.json is stale: run `python -m redactd.rules --export`")
        print("rules.generated.json is up to date")
