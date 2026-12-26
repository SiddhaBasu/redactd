"""H4 prototype (research only, not wired into product code): structure scanner for payment / data formats.

    analyse(text, variant="vocab"|"uses2") -> Structure(fmt, mask, regions)
      mask    : [(start, end)] character ranges of markup NAMES (XML element/attribute names incl. their brackets,
                xmlns / schemaLocation values, JSON keys incl. quotes, CSV header cells, SWIFT block ids / field tags /
                :86: sub-field codes, FIX "tag=", EDIFACT segment tags and documented qualifiers). Never values.
      regions : [(start, end, role)] value regions with role "party" | "institution" (anything else is "unknown").

Design: research/briefs/B13-h4-design.md; vocabularies only from research/data/field_dictionary.json (B10) and the
B13 role tables, never mined from dev documents. Hand-written linear scanners (no backtracking regex on input, no
xml/json parsers) so a TypeScript port can match token boundaries exactly.
"""
from __future__ import annotations
import json, os, re
from dataclasses import dataclass, field

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "../.."))

# ASCII-only character classes everywhere, so the TypeScript port (structure.ts) agrees on any input.
def _alpha(c): return ("a" <= c <= "z") or ("A" <= c <= "Z")
def _digit(c): return "0" <= c <= "9"
WS = " \t\r\n"
_UP = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; _LOW_T = str.maketrans(_UP, _UP.lower())
def _lower(s): return s.translate(_LOW_T)          # ASCII-only lower-casing (JS toLowerCase differs on some non-ASCII)

# ---------------------------------------------------------------- vocabularies (from B10 + B13 only)
def _camel_tokens(s):
    return set(re.findall(r"[A-Z][A-Za-z0-9]*[a-z0-9][A-Za-z0-9]*|[A-Z]{2,}[0-9]*", s))

def _snake(k: str) -> str:
    k = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", k.strip(WS)); return _lower(re.sub(r"[ \t\r\n\-.]+", "_", k)).strip("_")

def _load_vocab():
    d = json.load(open(os.path.join(ROOT, "research/data/field_dictionary.json")))
    xml, keys = set(), set()
    for f in d["formats"]:
        if f["id"] == "iso20022":
            for x in f["fields"]: xml |= _camel_tokens(x["tag"])
            for x in f["party_roles"] + f["agent_roles"] + f["never_redact"]: xml |= _camel_tokens(x)
        if f["id"] == "tabular_columns":
            for x in f["fields"]:
                for k in x["tag"].split("|"): keys.add(_snake(re.sub(r"\(.*?\)", "", k).replace("[]", "")))
            for k in f["never_redact"]: keys.add(_snake(k))
    xml |= {"Document", "GrpHdr", "PmtInf", "CdtTrfTxInf", "FinInstnId", "PstlAdr", "Id", "Othr", "OrgId", "PrvtId", "Amt", "Ccy"}
    keys.discard("")
    return xml, keys
XML_VOCAB, KEY_VOCAB = _load_vocab()

ISO_PARTY = {"Dbtr", "Cdtr", "UltmtDbtr", "UltmtCdtr", "InitgPty", "Ownr", "Invcr", "Invcee", "DbtrAcct", "CdtrAcct", "UltmtDbtrAcct",
             "UltmtCdtrAcct", "Acct", "Grnshee", "GrnshmtAdmstr", "RltdPties"}
ISO_AGENT = {"DbtrAgt", "CdtrAgt", "IntrmyAgt1", "IntrmyAgt2", "IntrmyAgt3", "PrvsInstgAgt1", "InstgAgt", "InstdAgt", "FwdgAgt", "Svcr",
             "RltdAgts", "DbtrAgtAcct", "CdtrAgtAcct"}
ISO_FREE = {"Ustrd", "AddtlNtryInf", "AddtlTxInf", "AddtlRmtInf", "InstrInf", "Inf", "AddtlInf"}
KEY_PARTY = {"employee", "owner", "owners", "customer", "account_holder", "account_owner", "payee", "recipient", "names", "beneficiary", "debtor",
             "creditor", "cardholder", "contact_name", "contact", "client", "member", "applicant"}
KEY_INST = {"employer", "bank", "institution", "routing", "routing_number", "wire_routing", "aba", "bic", "swift", "bank_name", "bank_city",
            "bank_address", "agent", "servicer", "issuer", "sort_code"}
KEY_PARTY |= {"payer", "by_order_of"}                       # B10: Plaid payment_meta payee/payer/by_order_of are persons
ACCOUNT_LEAF = ("account", "account_number", "acct", "acct_no", "iban", "bank_account", "account_id", "mask")
# NAD qualifiers: trading counterparties (buyer, supplier, ship-to, invoicee...) are PARTY slots, not financial
# institutions (deviation from the first B13 table, in the safe direction: B13 "never guess institution").
# Only bank-side qualifiers are institution.
NAD_INST = {"BK", "AB", "RB", "FW", "CA"}
NAD_PARTY = {"BE", "OY", "PE", "UD", "UC", "CN", "HH", "BY", "SU", "SH", "DP", "IV", "II", "SE", "MF", "PR"}
FIX_PARTY_452 = {"3", "11", "12", "24", "36"}; FIX_INST_452 = {"1", "4", "13", "17"}
FIX_PARTY_803 = {"2", "6", "7", "8", "9", "10"}; FIX_INST_803 = {"3", "5"}
EDI_QUAL_SEGS = {"NAD", "MOA", "RFF", "DTM", "QTY", "PRI", "FII", "CTA", "CUX", "TAX", "PAT", "ALC", "LOC", "BGM", "PAI", "FCA"}

@dataclass
class Structure:
    fmt: list = field(default_factory=list)
    mask: list = field(default_factory=list)
    regions: list = field(default_factory=list)

def export_vocab():
    """Everything structure.ts needs, as JSON (generated; test_structure checks it is not stale)."""
    return {"_generated_by": "python research/h4/structure.py --export", "XML_VOCAB": sorted(XML_VOCAB), "KEY_VOCAB": sorted(KEY_VOCAB)}

def _key_role(k):
    k = _snake(k)
    if k in KEY_INST or any(k.startswith(p + "_") for p in ("employer", "bank", "institution", "agent")): return "institution"
    if k in KEY_PARTY or any(k.startswith(p + "_") for p in ("employee", "owner", "customer", "payee", "recipient", "beneficiary")): return "party"
    return None

def _key_in_vocab(k):
    k = _snake(k)
    return k in KEY_VOCAB or any(k.endswith("_" + v) for v in KEY_VOCAB if v)

# ---------------------------------------------------------------- XML

def _name_end(t, i):
    n = len(t)
    while i < n and (_alpha(t[i]) or _digit(t[i]) or t[i] in "_:.-"): i += 1
    return i

def scan_xml(t, st, variant):
    n = len(t); i = 0; toks = []   # (kind, name, lt, gt_end, name_s, name_e, attrs[(as, ae, vs, ve, aname)])
    while True:
        i = t.find("<", i)
        if i < 0 or i + 1 >= n: break
        c = t[i + 1]
        if c in "?!":
            j = t.find(">", i); j = n if j < 0 else j + 1
            if t.startswith("<?xml", i): toks.append(("pi", None, i, j, i, j, []))
            i = j; continue
        close = c == "/"; s = i + 2 if close else i + 1
        if s >= n or not (_alpha(t[s]) or t[s] == "_"): i += 1; continue
        e = _name_end(t, s); name = t[s:e]; attrs = []; j = e; ok = False
        while j < n:
            while j < n and t[j] in " \t\r\n": j += 1
            if j < n and t[j] == ">": j += 1; ok = True; kind = "close" if close else "open"; break
            if j + 1 < n and t[j] == "/" and t[j + 1] == ">": j += 2; ok = True; kind = "self"; break
            if j < n and (_alpha(t[j]) or t[j] == "_") and not close:
                a_s = j; a_e = _name_end(t, j); j = a_e
                while j < n and t[j] in " \t": j += 1
                if j < n and t[j] == "=":
                    j += 1
                    while j < n and t[j] in " \t": j += 1
                    if j < n and t[j] in "\"'":
                        q = t[j]; k = t.find(q, j + 1)
                        if k < 0: break
                        attrs.append((a_s, a_e, j + 1, k, t[a_s:a_e])); j = k + 1; continue
                break
            break
        if not ok: i += 1; continue
        toks.append((kind, name, i, j, s, e, attrs)); i = j
    # pair matching with a stack
    # stack + per-name index of open positions: a close pops back to the nearest open of the same name (amortised O(1):
    # every open is pushed and popped once), unmatched closes cost O(1). No scan over the whole stack.
    stack = []; by_name = {}; matched = set(); pairs = 0
    for k, tk in enumerate(toks):
        if tk[0] == "open": by_name.setdefault(tk[1], []).append(len(stack)); stack.append(k)
        elif tk[0] == "close":
            pos = by_name.get(tk[1])
            if pos:
                depth = pos[-1]; matched.add(stack[depth]); matched.add(k); pairs += 1
                for kk in stack[depth:]: by_name[toks[kk][1]].pop()
                del stack[depth:]
    is_xml = any(tk[0] == "pi" for tk in toks) or pairs >= 3
    if not is_xml: return
    st.fmt.append("xml")
    uses = {}
    for k, tk in enumerate(toks):
        if tk[0] in ("open", "self") and (k in matched or tk[0] == "self"): uses[tk[1]] = uses.get(tk[1], 0) + 1
    def name_ok(nm):
        local = nm.split(":")[-1]
        return local in XML_VOCAB or (variant == "uses2" and uses.get(nm, 0) >= 2)
    for k, tk in enumerate(toks):
        kind, name, lt, gt, s, e, attrs = tk
        if kind == "pi": st.mask.append((lt, gt)); continue
        if not (k in matched or kind == "self") or not name_ok(name): continue
        # mask the tag minus the values of ordinary attributes
        cur = lt
        for a_s, a_e, v_s, v_e, an in attrs:
            if an.startswith("xmlns") or an.endswith("schemaLocation"): continue
            st.mask.append((cur, v_s)); cur = v_e
        st.mask.append((cur, gt))
    # roles: walk tokens with a stack of matched open elements; text between tags inherits the nearest role ancestor
    stk = []; prev_end = 0
    for k, tk in enumerate(toks):
        kind, name, lt, gt = tk[0], tk[1], tk[2], tk[3]
        if lt > prev_end and stk:
            role = None
            if stk[-1].split(":")[-1] not in ISO_FREE:
                for nm in reversed(stk):
                    ln = nm.split(":")[-1]
                    if ln in ISO_AGENT: role = "institution"; break
                    if ln in ISO_PARTY: role = "party"; break
            if role: st.regions.append((prev_end, lt, role))
        if kind == "open" and k in matched: stk.append(name)
        elif kind == "close" and k in matched:
            while stk and stk[-1] != name: stk.pop()
            if stk: stk.pop()
        prev_end = gt

# ---------------------------------------------------------------- JSON
def scan_json(t, st, variant):
    s = t.lstrip(WS)
    if not s or s[0] not in "{[": return
    n = len(t); i = 0; ctx = []   # stack of (container, key-at-entry)
    pending = None; keys = []; strs = []
    while i < n:
        c = t[i]
        if c == '"':
            j = i + 1
            while j < n and t[j] != '"': j += 2 if t[j] == "\\" else 1
            if j >= n: return                                   # unterminated string: not JSON
            k = j + 1
            while k < n and t[k] in " \t\r\n": k += 1
            if k < n and t[k] == ":": keys.append((i, j + 1, t[i + 1:j], [x[1] for x in ctx])); pending = t[i + 1:j]; i = k + 1; continue
            strs.append((i + 1, j, [x[1] for x in ctx] + [pending])); pending = None if ctx and ctx[-1][0] == "{" else pending; i = j + 1; continue
        if c in "{[": ctx.append((c, pending)); pending = None
        elif c in "}]":
            if ctx: ctx.pop()
            pending = None
        elif c == ",": pending = None if ctx and ctx[-1][0] == "{" else pending
        elif _digit(c) or c == "-":
            j = i
            while j < n and (_digit(t[j]) or t[j] in "-+.eE"): j += 1
            strs.append((i, j, [x[1] for x in ctx] + [pending])); i = j; continue
        i += 1
    if not keys: return
    st.fmt.append("json")
    uses = {}
    for _, _, k, _ in keys: uses[k] = uses.get(k, 0) + 1
    for a, b, k, _ in keys:
        if _key_in_vocab(k) or (variant == "uses2" and uses[k] >= 2): st.mask.append((a, b))
    for a, b, path in strs:
        role = None; leaf = _snake(path[-1]) if path and path[-1] else ""
        if leaf in ACCOUNT_LEAF: continue     # an account inside a "bank" object belongs to its holder: never institution by ancestry
        for k in reversed([p for p in path if p]):
            r = _key_role(k)
            if r: role = r; break
        if role: st.regions.append((a, b, role))

# ---------------------------------------------------------------- CSV / TSV / pipe tables
def scan_csv(t, st, variant, rule_spans):
    lines = []; pos = 0
    for ln in t.split("\n"): lines.append((pos, ln)); pos += len(ln) + 1
    i = 0
    while i < len(lines):
        best = None
        for d in (",", "\t", ";", "|"):
            cnt = lines[i][1].count(d)
            if cnt < 2: continue
            j = i
            while j < len(lines) and lines[j][1].count(d) == cnt: j += 1
            if j - i >= 3: best = (d, j); break
        if not best: i += 1; continue
        d, j = best; st.fmt.append("csv")
        hs, hl = lines[i]
        cells = []; cur = hs
        for part in hl.split(d): cells.append((cur, cur + len(part), part)); cur += len(part) + 1
        data_like = any(a < hs + len(hl) and hs < b for a, b in rule_spans)
        if not data_like:
            for a, b, part in cells:
                s2, e2 = a, b
                while s2 < e2 and t[s2] in " \"'": s2 += 1
                while e2 > s2 and t[e2 - 1] in " \"'": e2 -= 1
                if e2 > s2 and (_key_in_vocab(t[s2:e2]) or (variant == "uses2" and re.fullmatch(r"[A-Za-z _/#.()-]+", t[s2:e2]))): st.mask.append((s2, e2))
            roles = [_key_role(part.strip(" \"'")) for _, _, part in cells]
            for r in range(i + 1, j):
                rs, rl = lines[r]; cur = rs
                for c_i, part in enumerate(rl.split(d)):
                    if c_i < len(roles) and roles[c_i]: st.regions.append((cur, cur + len(part), roles[c_i]))
                    cur += len(part) + 1
        i = j

# ---------------------------------------------------------------- SWIFT MT
def _lines(t):
    """[(start, line)] split on \n only (JS and Python agree)."""
    out = []; pos = 0
    for ln in t.split("\n"): out.append((pos, ln)); pos += len(ln) + 1
    return out

_MT_TAG = re.compile(r":([0-9]{2}[A-Z]?):", re.ASCII)
def scan_swift(t, st):
    L = _lines(t)
    fields = []
    for pos, ln in L:
        m = _MT_TAG.match(ln)
        if m: fields.append((pos, pos + m.end(), m.group(1)))
    if not (t.lstrip(WS).startswith("{1:") or "{4:" in t or len(fields) >= 3): return
    st.fmt.append("swift")
    for m in re.finditer(r"\{[0-9]{1,3}:", t, re.ASCII): st.mask.append((m.start(), m.end()))
    for pos, ln in L:
        if ln.startswith("-}"): st.mask.append((pos, pos + 2))
    for m in re.finditer(r"\{([12]):([^{}]*)\}", t): st.regions.append((m.start(2), m.end(2), "institution"))
    for k, (a, b, tag) in enumerate(fields):
        st.mask.append((a, b)); end = fields[k + 1][0] if k + 1 < len(fields) else len(t)
        num = tag[:2]; seg = t[b:end]
        if num in ("50", "59"): st.regions.append((b, end, "party"))
        elif num in ("51", "52", "53", "54", "55", "56", "57"): st.regions.append((b, end, "institution"))
        elif num == "86":
            for sm in re.finditer(r"\?[0-9]{2}", seg): st.mask.append((b + sm.start(), b + sm.end()))
            for sm in re.finditer(r"/(ORDP|BENM)/", seg): st.mask.append((b + sm.start(), b + sm.end()))
            for sm in re.finditer(r"\?(3[0-4])([^?\n]*)", seg):
                st.regions.append((b + sm.start(2), b + sm.end(2), "institution" if sm.group(1) == "30" else "party"))
            for sm in re.finditer(r"/(ORDP|BENM)/([^/\n]*)", seg): st.regions.append((b + sm.start(2), b + sm.end(2), "party"))

# ---------------------------------------------------------------- FIX
_FIX_TAG = re.compile(r"([0-9]{1,5})=")
def scan_fix(t, st):
    i = t.find("8=FIX")
    if i < 0: return
    st.fmt.append("fix")
    flds = []; n = len(t); j = i
    while j < n:
        m = _FIX_TAG.match(t, j)
        if not m: j += 1; continue
        k = m.end()
        while k < n and t[k] not in "\x01|\n" and not t.startswith("^A", k): k += 1
        flds.append((m.start(), m.end(), m.group(1), m.end(), k)); j = k + (2 if t.startswith("^A", k) else 1)
    for a, b, *_ in flds: st.mask.append((a, b))
    for k, (a, b, tag, vs, ve) in enumerate(flds):
        if tag not in ("448", "523"): continue
        rt = "452" if tag == "448" else "803"; role = None
        for a2, b2, tag2, vs2, ve2 in flds[k + 1:]:
            if tag2 == tag: break
            if tag2 == rt:
                code = t[vs2:ve2]
                if tag == "448": role = "party" if code in FIX_PARTY_452 else "institution" if code in FIX_INST_452 else None
                else: role = "party" if code in FIX_PARTY_803 else "institution" if code in FIX_INST_803 else None
                break
        if role: st.regions.append((vs, ve, role))

# ---------------------------------------------------------------- EDIFACT
def scan_edifact(t, st):
    s = t.lstrip(WS)
    if not (s.startswith("UNA") or s.startswith("UNB+") or s.startswith("UNH+")): return
    st.fmt.append("edifact")
    n = len(t); i = t.find(s[:3]); seg_s = i
    while seg_s < n:
        j = seg_s
        while j < n and t[j] != "'": j += 2 if t[j] == "?" else 1
        while seg_s < j and t[seg_s] in WS: seg_s += 1
        tag = t[seg_s:seg_s + 3]
        if re.fullmatch(r"[A-Z]{3}", tag or ""):
            st.mask.append((seg_s, seg_s + 3))
            if tag in EDI_QUAL_SEGS and seg_s + 3 < j and t[seg_s + 3] == "+":
                q_s = seg_s + 4; q_e = q_s
                while q_e < j and t[q_e] not in "+:": q_e += 1
                if q_e > q_s and re.fullmatch(r"[A-Z0-9]{1,3}", t[q_s:q_e]): st.mask.append((q_s, q_e))
                q = t[q_s:q_e]
                if tag == "NAD": role = "institution" if q in NAD_INST else "party" if q in NAD_PARTY else None
                elif tag == "CTA": role = "party"
                else: role = None
                if tag == "FII":
                    # FII+qual+C078 account holder (account:holder name)+C088 institution id...: element 2 party, 3+ institution
                    e2s = q_e + 1 if q_e < j and t[q_e] == "+" else q_e; e2e = e2s
                    while e2e < j and t[e2e] != "+": e2e += 2 if t[e2e] == "?" else 1
                    st.regions.append((e2s, e2e, "party")); st.regions.append((e2e, j, "institution"))
                elif role: st.regions.append((q_e, j, role))
        seg_s = j + 1

# ---------------------------------------------------------------- NACHA (positional) and W-2 / 1099 (labels)
def scan_nacha(t, st):
    lines = t.split("\n")
    # NACHA is ASCII by specification; positional columns are only meaningful (and identical in JS) on ASCII text
    if not t.isascii() or not lines or not lines[0].startswith("101") or sum(1 for l in lines if l[:1] in "15678 9") < len(lines) - 1: return
    st.fmt.append("nacha"); pos = 0
    def reg(a, b, r):
        if b > a: st.regions.append((a, b, r))
    for l in lines:
        rt = l[:1]
        if rt in ("1", "5"): reg(pos, pos + len(l), "institution")
        elif rt == "6":
            reg(pos + 3, pos + min(len(l), 12), "institution")
            reg(pos + 12, pos + min(len(l), 29), "party")
            reg(pos + 39, pos + min(len(l), 76), "party")
        pos += len(l) + 1

_LABEL = re.compile(r"\b(employer|payer|employee|recipient)(?:'s|’s)?\b", re.I | re.ASCII)
def scan_tax_form(t, st):
    head = t.encode("utf-16-le", "surrogatepass")[:400].decode("utf-16-le", "ignore")   # first 200 UTF-16 units, as in JS
    if not re.search(r"(\bform[ \t]+1099\b|\b1099-[A-Z]{2,4}\b|\bW-?2\b)", head, re.I | re.ASCII): return
    st.fmt.append("taxform"); marks = [(m.start(), "institution" if _lower(m.group(1)) in ("employer", "payer") else "party") for m in _LABEL.finditer(t)]
    for k, (a, role) in enumerate(marks):
        b = marks[k + 1][0] if k + 1 < len(marks) else len(t)
        st.regions.append((a, b, role))

# ---------------------------------------------------------------- entry point
def analyse(text: str, variant: str = "vocab", rule_spans=()) -> Structure:
    st = Structure()
    scan_xml(text, st, variant); scan_json(text, st, variant)
    scan_swift(text, st); scan_fix(text, st); scan_edifact(text, st); scan_nacha(text, st)
    if not st.fmt: scan_csv(text, st, variant, list(rule_spans))
    scan_tax_form(text, st)
    st.mask = _union(st.mask)
    return st

def _union(rs):
    out = []
    for a, b in sorted(r for r in rs if r[1] > r[0]):
        if out and a <= out[-1][1]: out[-1][1] = max(out[-1][1], b)
        else: out.append([a, b])
    return [tuple(x) for x in out]

def role_at(st: Structure, a: int, b: int) -> str:
    """Role of the innermost (shortest) region that contains the span's midpoint; 'unknown' if none."""
    mid = (a + b) // 2; best = None
    for s, e, r in st.regions:
        if s <= mid < e and (best is None or e - s < best[1] - best[0]): best = (s, e, r)
    return best[2] if best else "unknown"


if __name__ == "__main__":
    import sys
    if "--export" in sys.argv:
        with open(os.path.join(HERE, "structure_vocab.json"), "w") as f: json.dump(export_vocab(), f, indent=1); f.write("\n")
