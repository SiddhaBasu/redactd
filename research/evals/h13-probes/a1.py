# Scout's reading of the EXP-005 A1 rule spec, for the critique only (not product code).
import re,sys,json,collections
sys.path.insert(0,".")
from redactd.rules import luhn
W=r"[ \t]*\n[ \t]*"          # a line break with indentation
FL="[A-CEGHJ-PR-TW-Z]"; SL="[A-CEGHJ-NPR-TW-Z]"
D1=rf"(?:\d|{W}\d| \d)"     # optional single space or wrap before a digit
NINO=re.compile(rf"(?<![A-Za-z0-9])(?!BG|GB|NK|KN|NT|TN|ZZ)({FL}{SL}(?: |{W})?\d{D1}{{5}}(?: |{W})?[A-D])(?![A-Za-z0-9])")
NINO_STRICT=re.compile(rf"(?<![A-Za-z0-9])(?!BG|GB|NK|KN|NT|TN|ZZ)({FL}{SL} ?\d\d ?\d\d ?\d\d ?[A-D])(?![A-Za-z0-9])")
AT=r"(?:\s+at\s+|\s*\[at\]\s*|\s*\(at\)\s*|\s+AT\s+)"; DOT=r"(?:\s+dot\s+|\s*\[dot\]\s*|\s*\(dot\)\s*|\.)"
EMO=re.compile(rf"(?<![\w.+-])([\w.+-]{{2,64}}{AT}[\w-]{{1,63}}(?:{DOT}[\w-]{{1,63}}){{0,6}}{DOT}[A-Za-z]{{2,6}})(?![\w])")
def emo_ok(v): return bool(re.search(r"\bat\b|\[at\]|\(at\)|\bAT\b|\bdot\b|\[dot\]|\(dot\)",v))
PHS=re.compile(r"(?<![\d.,-])(\d(?: \d){9,14})(?![\d.,]?\d)")
SSNW=re.compile(rf"\b(\d{{3}}-(?:{W})?\d{{2}}-(?:{W})?\d{{4}})\b")
CARDW=re.compile(rf"\b((?:\d(?:[ -]|{W})?){{12,18}}\d)\b")
def card_ok(v):
    d=re.sub(r"\D","",v); return 13<=len(d)<=19 and luhn(d) and "\n" in v
RULES={"uk_nino":(NINO,None),"email_obfuscated":(EMO,emo_ok),"phone_spaced":(PHS,None),"ssn_wrapped":(SSNW,lambda v:"\n" in v),"card_wrapped":(CARDW,card_ok)}
def hits(text):
    for rid,(rx,ok) in RULES.items():
        for m in rx.finditer(text):
            v=m.group(1)
            if ok and not ok(v): continue
            yield rid,m.start(1),m.end(1),v
