"""Span post-processing shared by the API and (as a line-for-line port) the browser: apps/web/lib/redact.ts.

    finalize(text, raw_spans, Options) -> list[Span]
        trim -> thresholds -> markup mask -> merge (with provenance) -> precision filters -> propagate -> markup mask
        -> close leaks -> markup mask -> user terms -> institution slots -> keep-last-4

Keep this file and redact.ts in step; tests/test_rule_parity.py runs both on the same inputs.
Only ASCII character classes are used for boundary logic so Python and JavaScript agree.
"""
from __future__ import annotations
import re
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, field, asdict
from . import lexicon as lex
from . import structure as _structure

@dataclass
class Span:
    start: int
    end: int
    type: str
    source: str                      # "rules" | "openmed" | "gliner" | "distilled" | "slm" | "propagated" | "manual" | "custom"
    score: float | None = None       # model confidence; None for rules
    label: str | None = None         # rule id or the model's fine label
    why: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)

@dataclass
class Options:
    sensitivity: float = 0.35        # floor for model scores; per-type thresholds below can only raise it
    thresholds: dict | None = None   # {source: {type: min_score}}; None -> lexicon.THRESHOLDS
    solo_thresholds: dict | None = None   # {source: {fine_label: min_score}} for findings nothing else supports; None -> lexicon
    org_allowlist: bool = True       # drop ORG spans that are public bodies / regulators / exchanges / networks
    drop_nonpersonal_dates: bool = True   # drop "Q3 2025", "FY2024", bare years
    keep_last4: bool = False         # leave the last four digits of long financial identifiers visible
    custom_terms: list[str] = field(default_factory=list)   # always redact these strings
    allow_terms: list[str] = field(default_factory=list)    # never redact these strings
    exclude_types: list[str] = field(default_factory=list)  # e.g. ["ORG", "DATE"] for the "Share with LLM" preset
    structure: bool = True           # recognise payment / data formats: field names are never redacted, person-name
                                     # findings in bank / agent slots become ORG (redactd/structure.py)
    institution_ids: str = "redact"  # "keep": leave names, addresses and identifiers in bank / agent slots visible

def _is_letter(c: str) -> bool: return ("a" <= c <= "z") or ("A" <= c <= "Z")
def _is_digit(c: str) -> bool: return "0" <= c <= "9"
def _is_upper(c: str) -> bool: return c.upper() == c and c.lower() != c
def _has_digit(v: str) -> bool: return any(_is_digit(c) for c in v)
def _has_alnum(v: str) -> bool: return any(_is_letter(c) or _is_digit(c) or ord(c) > 127 for c in v)
WS = " \t\n\r\f\v\u00a0"
TRIM_CHARS = WS + ",;:"

def trim_bounds(text: str, s: int, e: int) -> tuple[int, int]:
    """Tokenizer offsets can include a leading space or trailing punctuation. Never strip brackets:
    that once turned "(415)" into "([CONTACT_2]"."""
    while s < e and text[s] in TRIM_CHARS: s += 1
    while e > s and text[e - 1] in TRIM_CHARS: e -= 1
    return s, e

def snap_digits(text: str, s: int, e: int) -> tuple[int, int]:
    """A finding that cuts a run of digits, or a run of letters, in half is widened to the whole run (each class on
    its own, so "75Corona" stays two runs). Otherwise the redacted part can reappear in clear elsewhere once its
    neighbours are replaced (the leak check found both cases), and the part left visible usually gives it away."""
    if s < e:
        for same in (_is_digit, _is_letter):
            if same(text[s]):
                while s > 0 and same(text[s - 1]): s -= 1
            if same(text[e - 1]):
                while e < len(text) and same(text[e]): e += 1
    return s, e

def occurrences(text: str, v: str) -> list[tuple[int, int]]:
    """Every place `v` occurs as a value. Letters-only values must not be glued to other letters ("Art" does not
    match inside "Article"); short numeric values must not be glued to other digits. Longer values that contain
    digits match anywhere, so identifiers glued to text (SWIFT/FIX fields) are still caught."""
    if not v: return []
    digit = _has_digit(v); out = []; n = len(v); i = text.find(v)
    while i >= 0:
        j = i + n; ok = True
        if not digit:
            if _is_letter(v[0]) and i > 0 and _is_letter(text[i - 1]): ok = False
            if _is_letter(v[-1]) and j < len(text) and _is_letter(text[j]): ok = False
        elif n < 6:
            if _is_digit(v[0]) and i > 0 and _is_digit(text[i - 1]): ok = False
            if _is_digit(v[-1]) and j < len(text) and _is_digit(text[j]): ok = False
        if ok: out.append((i, j)); i = text.find(v, j)
        else: i = text.find(v, i + 1)
    return out

def _boundary_ok(text: str, v: str, i: int, j: int, digit: bool) -> bool:
    n = j - i
    if not digit:
        if _is_letter(v[0]) and i > 0 and _is_letter(text[i - 1]): return False
        if _is_letter(v[-1]) and j < len(text) and _is_letter(text[j]): return False
    elif n < 6:
        if _is_digit(v[0]) and i > 0 and _is_digit(text[i - 1]): return False
        if _is_digit(v[-1]) and j < len(text) and _is_digit(text[j]): return False
    return True

def occurrences_many(text: str, values: list[str]) -> list[tuple[int, int, int]]:
    """occurrences() for many values in ONE pass over the text: -> [(start, end, index into values)], ordered by
    start, then by value order. Same result per value as occurrences() (left to right, non-overlapping). A 1 MB
    document with thousands of distinct values would otherwise need thousands of full scans."""
    K = 4
    by_key: dict[str, list[int]] = {}; lens = set()
    for k, v in enumerate(values):
        if len(v) < 2: continue
        key = v[:K]; lens.add(len(key)); by_key.setdefault(key, []).append(k)
    if not by_key: return []
    lens = sorted(lens); digit = [_has_digit(v) for v in values]; nxt = [0] * len(values); out = []; L = len(text)
    for i in range(L):
        for kl in lens:
            cand = by_key.get(text[i:i + kl])
            if not cand: continue
            for k in cand:
                v = values[k]; j = i + len(v)
                if i < nxt[k] or j > L or not text.startswith(v, i): continue
                if _boundary_ok(text, v, i, j, digit[k]): out.append((i, j, k)); nxt[k] = j
    return out

# ---------------------------------------------------------------- merge
_SPECIFIC = {"HEALTH": 1}      # tie-break between equally long model findings (mirrored in redact.ts)
def merge_spans(text: str, spans: list[Span]) -> list[Span]:
    """Union overlapping spans. Type: a rule covering at least half of the union wins (validated patterns beat model
    guesses); otherwise the longest member. Provenance (sources, why, max model score) is kept for the review UI."""
    spans = sorted((s for s in spans if s.end > s.start), key=lambda s: (s.start, s.end))
    groups: list[list[Span]] = []; end = -1
    for s in spans:
        if groups and s.start < end: groups[-1].append(s); end = max(end, s.end)
        else: groups.append([s]); end = s.end
    out = []
    for g in groups:
        a, b = g[0].start, max(x.end for x in g)
        best = None
        for x in g:  # first longest rule member that covers >= half
            if x.source == "rules" and 2 * (x.end - x.start) >= (b - a) and (best is None or x.end - x.start > best.end - best.start): best = x
        if best is None:   # longest model finding; on equal length the more specific category wins (Health info over Demographics)
            for x in g:
                if best is None or (x.end - x.start, _SPECIFIC.get(x.type, 0)) > (best.end - best.start, _SPECIFIC.get(best.type, 0)): best = x
        scores = [x.score for x in g if x.score is not None]
        sources, why = [], []
        for x in g:
            for src in (x.sources or [x.source]):
                if src not in sources: sources.append(src)
            for w in x.why:
                if w not in why: why.append(w)
        out.append(Span(a, b, best.type, best.source, max(scores) if scores else None, best.label, why, sources))
    return out

# ---------------------------------------------------------------- precision filters
_WS = re.compile(r"[ \t\n\r\f\v]+")
def norm_term(v: str) -> str:
    v = _WS.sub(" ", v).strip(WS).lower()
    while v and v[-1] in ".,;:": v = v[:-1]
    if v.startswith("the "): v = v[4:]
    return v

_PUBLIC_RX = re.compile(lex.PUBLIC_BODY_PATTERN, re.ASCII | re.IGNORECASE)
_NONPERSONAL_DATE_RX = re.compile(lex.NONPERSONAL_DATE_PATTERN, re.ASCII | re.IGNORECASE)
_ORG_ALLOW = frozenset(lex.ORG_ALLOWLIST); _GENERIC = frozenset(lex.GENERIC_TERMS)

def is_public_body(v: str) -> bool:
    n = norm_term(v)
    return n in _ORG_ALLOW or _PUBLIC_RX.fullmatch(n) is not None

def is_nonpersonal_date(v: str) -> bool:
    return _NONPERSONAL_DATE_RX.fullmatch(v.strip(WS)) is not None

_DATE_CUE_RX = re.compile(lex.DATE_CUE_PATTERN, re.ASCII | re.IGNORECASE)
_DURATION_RX = re.compile(lex.DURATION_PATTERN, re.ASCII | re.IGNORECASE)
_LABEL_RX = re.compile(r"[A-Za-z]|[A-Z]+(?: [A-Z]+)*", re.ASCII)

def implausible(v: str, sp: Span) -> bool:
    """Shape checks for findings that ONLY a model made (no rule agrees): dates without any date in them, bare
    durations, and capitalised labels tagged as secrets. Mirrored in redact.ts. (Model-only DEMOGRAPHIC findings are
    NOT shape-checked: the Standard model files health conditions and drugs under DEMOGRAPHIC too.)"""
    if sp.source == "rules" or "rules" in sp.sources: return False
    if TRIM_WHY in sp.why: return False    # a value cut off a field name ("?32JOHN DOE" -> "JOHN DOE") is not a label
    v = v.strip(WS)
    if sp.type == "DATE": return _DATE_CUE_RX.search(v) is None or _DURATION_RX.fullmatch(v) is not None
    if sp.type == "SECRET": return _LABEL_RX.fullmatch(v) is not None   # "CVV", "SWIFT BIC", "D"
    return False

def passes_filters(text: str, sp: Span, o: Options, allow: frozenset) -> bool:
    v = text[sp.start:sp.end]
    if not _has_alnum(v): return False
    if sp.type in o.exclude_types: return False
    if allow and norm_term(v) in allow: return False
    if sp.source in ("manual", "custom"): return True
    if norm_term(v) in _GENERIC and not (sp.type == "NAME" and v[:1].isupper() and norm_term(v) in _COMMON): return False   # "Banks" can be a surname
    if o.org_allowlist and sp.type == "ORG" and is_public_body(v): return False
    if o.drop_nonpersonal_dates and sp.type == "DATE" and is_nonpersonal_date(v): return False
    if implausible(v, sp): return False
    return True

def above_threshold(sp: Span, o: Options) -> bool:
    if sp.score is None: return True
    th = (o.thresholds if o.thresholds is not None else lex.THRESHOLDS).get(sp.source, {}).get(sp.type, 0.0)
    return sp.score >= max(th, 0.0)

def drop_unsupported(spans: list[Span], o: Options) -> list[Span]:
    """Drop model findings that no rule and no other model overlaps, when their score is under the per-label
    'solo' threshold. Input and output order is preserved."""
    table = o.solo_thresholds if o.solo_thresholds is not None else lex.SOLO_THRESHOLDS
    if not table: return spans
    by_other: dict[str, tuple[list[int], list[int]]] = {}
    def others(src):
        if src not in by_other:
            xs = sorted((x.start, x.end) for x in spans if x.source != src)
            starts = [a for a, _ in xs]; pmax = []; m = -1
            for _, b in xs: m = max(m, b); pmax.append(m)
            by_other[src] = (starts, pmax)
        return by_other[src]
    out = []
    for sp in spans:
        th = table.get(sp.source, {}).get(sp.label or "", 0.0) if sp.score is not None else 0.0
        if th > 0 and sp.score < th:
            starts, pmax = others(sp.source)
            i = bisect_left(starts, sp.end) - 1          # last other span starting before this one ends
            if i < 0 or pmax[i] <= sp.start: continue    # nothing overlaps: unsupported and under threshold
        out.append(sp)
    return out

# ---------------------------------------------------------------- propagation (consistency + coreference)
_POSSESSIVE = re.compile(r"['’]s$")
_SPLIT = re.compile(r"[ \t\n\r\f\v,]+")
_EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){1,8}", re.ASCII)
_HANDLE = re.compile(r"[A-Za-z0-9._-]+", re.ASCII)
_STOP = frozenset(lex.NAME_PART_STOP); _COMMON = frozenset(lex.COMMON_WORD_NAMES)

def name_parts(v: str) -> list[str]:
    base = _POSSESSIVE.sub("", v)
    parts = []
    for p in _SPLIT.split(base):
        p = _POSSESSIVE.sub("", p.strip(".,;:()\"'"))
        if p: parts.append(p)
    return parts

def name_variants(v: str) -> list[tuple[str, str]]:
    """Other ways a detected person name is written: its parts, ALL-CAPS forms, and initials. -> [(string, why)]"""
    out: list[tuple[str, str]] = []; seen = {v}
    def add(s, why):
        if s not in seen and len(s) >= 2: seen.add(s); out.append((s, why))
    base = _POSSESSIVE.sub("", v)
    if len(base) >= 3: add(base, "possessive form of a detected name")
    parts = [p for p in name_parts(v) if p.lower() not in _STOP]
    for p in parts:
        if len(p) >= 3 and _is_upper(p[0]): add(p, "part of a detected name")
    if len(base) >= 5 and base.upper() != base: add(base.upper(), "detected name in capitals")
    for p in parts:
        if len(p) >= 4 and _is_upper(p[0]) and p.upper() != p and p.lower() not in _COMMON: add(p.upper(), "part of a detected name in capitals")
    alpha = _alpha_parts(parts)
    if len(alpha) >= 2:
        f, l = alpha[0], alpha[-1]
        for s in (f"{f[0]}. {l}", f"{f[0]}.{l}", f"{f[0]} {l}"): add(s, "initial + surname of a detected name")
        ini = "".join(p[0] for p in alpha)
        if 2 <= len(ini) <= 4: add(ini, "initials of a detected name")
    if H13_VARIANTS:
        order = _given_first(v) or alpha
        if len(order) >= 2:
            f, l = order[0], order[-1]
            for s in (f"{f[0]}. {l}", f"{f[0]}.{l}", f"{f[0]} {l}"): add(s, "initial + surname of a detected name")
            ini = "".join(p[0] for p in order)
            if 2 <= len(ini) <= 4:
                add(ini, "initials of a detected name")
                add(".".join(ini) + ".", "initials of a detected name"); add(". ".join(ini) + ".", "initials of a detected name")
    return out

H13_VARIANTS = True    # H13 (EXP-005): "Last, First" reorder + dotted initials
H13_NICKNAMES = True   # H13 (EXP-005): short forms that are a prefix of a detected first name

def _alpha_parts(parts: list[str]) -> list[str]:
    return [p for p in parts if len(p) >= 2 and "A" <= p[0] <= "Z" and all(_is_letter(c) or c in "-'" for c in p)]

def _given_first(v: str) -> list[str]:
    """"Doe, Jane [Ann]" -> ["Jane", "Ann", "Doe"]; [] when the name is not written surname-first (one comma, both sides)."""
    base = _POSSESSIVE.sub("", v)
    if base.count(",") != 1: return []
    head, tail = base.split(",")
    h = _alpha_parts([p for p in name_parts(head) if p.lower() not in _STOP])
    t = _alpha_parts([p for p in name_parts(tail) if p.lower() not in _STOP])
    return t + h if h and t else []

def nickname_variants(v: str) -> list[str]:
    """Short forms of a detected person's given name: a capitalised 3-5 letter proper prefix of a given name of 5+
    letters, optionally + "i" / "y" / "ie" ("Kat", "Katie" for "Katherine"). Common words and name stop-words excluded."""
    order = _given_first(v) or _alpha_parts([p for p in name_parts(v) if p.lower() not in _STOP])
    if len(order) < 2: return []
    f = order[0]
    if len(f) < 5 or not all(_is_letter(c) for c in f) or f.upper() == f: return []
    out = []
    for k in range(3, min(5, len(f) - 1) + 1):
        for suf in ("", "i", "y", "ie"):
            s = f[:k] + suf
            if s == f or len(s) >= len(f) or s in out: continue
            low = s.lower()
            if low in _COMMON or low in _STOP or low in _GENERIC: continue
            out.append(s)
    return out

def propagate_spans(text: str, spans: list[Span], min_len: int = 3) -> list[Span]:
    """Redact every other occurrence of each detected value, plus the coreferent forms of person names:
    name parts, initials ("P. Raman", "PR"), possessives, ALL-CAPS headers, and email addresses / login handles
    whose local part contains a detected name."""
    extra: list[Span] = []; seen: set[tuple[str, str]] = set(); handle_parts: list[str] = []
    needles: list[str] = []; meta: list[tuple[str, str | None, str]] = []      # value -> (type, label, why)
    for sp in spans:
        v = text[sp.start:sp.end]
        if len(v) < min_len or (v, sp.type) in seen: continue
        seen.add((v, sp.type))
        needles.append(v); meta.append((sp.type, sp.label, "same value as another finding"))
        if sp.type == "NAME":
            for s, why in name_variants(v):
                needles.append(s); meta.append(("NAME", sp.label, why))
            if H13_NICKNAMES:
                for s in nickname_variants(v):
                    needles.append(s); meta.append(("NAME", sp.label, "short form of a detected first name"))
            for p in name_parts(v):
                if len(p) >= 5 and p.lower() not in _STOP and p.lower() not in _COMMON and all(_is_letter(c) for c in p):
                    if p.lower() not in handle_parts: handle_parts.append(p.lower())
    for a, b, k in occurrences_many(text, needles):
        t, lab, why = meta[k]
        extra.append(Span(a, b, t, "propagated", None, lab, [why], ["propagated"]))
    if handle_parts:
        for m in _EMAIL.finditer(text):
            local = m.group().split("@")[0].lower()
            if any(p in local for p in handle_parts):
                extra.append(Span(m.start(), m.end(), "CONTACT", "propagated", None, "email", ["email address contains a detected name"], ["propagated"]))
        for m in _HANDLE.finditer(text):
            a, b = m.start(), m.end()
            while a < b and text[a] in "._-": a += 1
            while b > a and text[b - 1] in "._-": b -= 1
            tok = text[a:b]; low = tok.lower()
            if any(_is_digit(c) or c in "._" for c in tok) and any(_is_letter(c) for c in tok) and any(p in low for p in handle_parts):
                extra.append(Span(a, b, "NAME", "propagated", None, "user_name", ["login or handle contains a detected name"], ["propagated"]))
    # existing findings keep their identity; propagated spans only add coverage
    starts = [sp.start for sp in spans]   # spans are merged: sorted and non-overlapping
    def covered(x):
        i = bisect_right(starts, x.start) - 1
        return i >= 0 and spans[i].end >= x.end
    extra = [x for x in extra if not covered(x)]
    if not extra: return spans
    return merge_spans(text, list(spans) + extra)

# ---------------------------------------------------------------- user terms + keep-last-4
def apply_terms(text: str, spans: list[Span], custom_terms: list[str], allow_terms: list[str]) -> list[Span]:
    allow = frozenset(norm_term(t) for t in allow_terms if norm_term(t))
    if allow: spans = [s for s in spans if norm_term(text[s.start:s.end]) not in allow]
    extra = []
    for t in custom_terms:
        t = t.strip(WS)
        if len(t) < 2: continue
        low, tl, i = text.lower(), t.lower(), 0
        if len(low) != len(text): low = text  # exotic case mappings change length; fall back to exact case
        while True:
            i = low.find(tl, i)
            if i < 0: break
            extra.append(Span(i, i + len(t), "CUSTOM", "custom", None, "custom_term", ["matches one of your custom terms"], ["custom"]))
            i += len(t)
    return merge_spans(text, spans + extra) if extra else spans

def keep_last4(text: str, spans: list[Span]) -> list[Span]:
    """Shrink long financial identifiers so their last four digits stay visible; drop already-masked partials."""
    out = []
    for sp in spans:
        if sp.type != "FIN_ID": out.append(sp); continue
        if sp.label in lex.MASKED_RULE_IDS: continue          # "****4471" is already a last-4 form: leave as is
        v = text[sp.start:sp.end]
        if sum(1 for c in v if _is_digit(c)) < 8: out.append(sp); continue
        k, e = 0, sp.end
        while e > sp.start and k < 4:
            e -= 1
            if _is_digit(text[e]): k += 1
            elif not (text[e] in " -"): break
        if k == 4:
            a, b = trim_bounds(text, sp.start, e)
            while b > a and text[b - 1] in " -": b -= 1
            if b > a: out.append(Span(a, b, sp.type, sp.source, sp.score, sp.label, sp.why + ["last 4 digits kept visible"], sp.sources))
        else: out.append(sp)
    return out

# ---------------------------------------------------------------- the whole post-processing chain
def close_leaks(text: str, spans: list[Span], o: Options, allow: frozenset) -> list[Span]:
    """Zero-leak invariant: after every filter has run, any value that is still being redacted must be redacted at
    ALL of its occurrences. (A propagated occurrence can be lost when it was merged into a longer finding that a
    precision filter then dropped.) Uncovered occurrences are added back; nothing is removed."""
    for _ in range(2):
        vals: list[str] = []; types: dict[str, Span] = {}
        for sp in spans:
            v = text[sp.start:sp.end]
            if len(v) >= 3 and v not in types: types[v] = sp; vals.append(v)
        if not vals: return spans
        starts = [sp.start for sp in spans]; extra = []
        for a, b, k in occurrences_many(text, vals):
            i = bisect_right(starts, a) - 1
            if i >= 0 and spans[i].end >= b: continue
            src = types[vals[k]]
            extra.append(Span(a, b, src.type, "propagated", None, src.label, ["same value as another finding"], ["propagated"]))
        extra = outside_placeholders(text, extra)
        if not extra: return spans
        spans = merge_spans(text, list(spans) + extra)
    return spans

PLACEHOLDER = re.compile(r"\[[A-Z_]+_[0-9a-f]+\]", re.ASCII)

def outside_placeholders(text: str, spans: list[Span]) -> list[Span]:
    """Drop findings that sit inside a placeholder the document already contains ("[NAME_1]" from an earlier
    redaction). Redacting inside one would corrupt it and collide with the placeholders we generate."""
    if "[" not in text: return spans
    toks = [m.span() for m in PLACEHOLDER.finditer(text)]
    if not toks: return spans
    starts = [a for a, _ in toks]; out = []
    for sp in spans:
        i = bisect_right(starts, sp.start) - 1
        if i >= 0 and sp.end <= toks[i][1] and sp.source not in ("manual", "custom"): continue
        out.append(sp)
    return out

# ---------------------------------------------------------------- structure: markup names and institution slots
TRIM_WHY = "trimmed off a markup name"
def _ruled(sp: Span) -> bool: return sp.source == "rules" or "rules" in sp.sources

def apply_mask(text: str, spans: list[Span], mask: list[tuple[int, int]]) -> list[Span]:
    """Drop model findings that lie wholly inside markup names; cut the masked characters off partial overlaps and keep
    the value pieces. Rule-backed, manual and custom findings are never touched. Mirrored in redact.ts applyMask()."""
    if not mask: return spans
    starts = [a for a, _ in mask]; out = []
    for sp in spans:
        if _ruled(sp) or sp.source in ("manual", "custom"): out.append(sp); continue
        i = max(0, bisect_right(starts, sp.start) - 1); pieces = []; cur = sp.start
        while i < len(mask) and mask[i][0] < sp.end:
            a, b = mask[i]
            if b > cur:
                if a > cur: pieces.append((cur, min(a, sp.end)))
                cur = max(cur, b)
            i += 1
        if cur < sp.end: pieces.append((cur, sp.end))
        if pieces == [(sp.start, sp.end)]: out.append(sp); continue
        for a, b in pieces:
            a, b = trim_bounds(text, a, b)
            if b > a and _has_alnum(text[a:b]):
                out.append(Span(a, b, sp.type, sp.source, sp.score, sp.label, sp.why + [TRIM_WHY], list(sp.sources)))
    return out

def _unruled_mask(mask, rule):
    """Mask ranges that no rule finding overlaps (sorted sweep, O((m + r) log r))."""
    rule = sorted(rule); starts = [a for a, _ in rule]; pmax = []; m = -1
    for _, b in rule: m = max(m, b); pmax.append(m)
    out = []
    for a, b in mask:
        i = bisect_left(starts, b) - 1             # last rule finding starting before this range ends
        if i < 0 or pmax[i] <= a: out.append((a, b))
    return out

_INSTITUTION_KEEP_TYPES = frozenset({"NAME", "ORG", "ADDRESS", "FIN_ID", "GOV_ID"})
def apply_roles(spans: list[Span], st, institution_ids: str) -> list[Span]:
    """Findings wholly inside an institution slot: person-name findings become ORG; with institution_ids "keep", names,
    addresses and identifiers there are left visible. Mirrored in redact.ts applyRoles()."""
    if not st.regions: return spans
    res = []
    for sp in spans:
        inst = (_structure.role_at(st, sp.start, sp.end) == "institution" and _structure.role_at(st, sp.start, sp.start + 1) == "institution"
                and _structure.role_at(st, sp.end - 1, sp.end) == "institution")
        if inst:
            if institution_ids == "keep" and sp.type in _INSTITUTION_KEEP_TYPES: continue
            if sp.type == "NAME": sp = Span(sp.start, sp.end, "ORG", sp.source, sp.score, sp.label, sp.why + ["institution slot"], list(sp.sources))
        res.append(sp)
    return res

def finalize(text: str, raw: list[Span], o: Options | None = None) -> list[Span]:
    o = o or Options()
    allow = frozenset(norm_term(t) for t in o.allow_terms if norm_term(t))
    if o.structure:   # values typed by their field position in NACHA / EDIFACT records: rule-backed findings
        raw = list(raw) + [Span(a, b, t, "rules", None, lab, [_structure.FIELD_WHY], ["rules", "structure"])
                           for a, b, t, lab in _structure.field_spans(text)]
    kept = []
    for sp in raw:
        s, e = trim_bounds(text, sp.start, sp.end)
        if e <= s or not above_threshold(sp, o): continue
        if sp.source not in ("manual", "custom"): s, e = snap_digits(text, s, e)
        kept.append(Span(s, e, sp.type, sp.source, sp.score, sp.label, list(sp.why), list(sp.sources)))
    # structure: field names of recognised formats are never redacted (a mask range a rule finding overlaps is dropped
    # from the mask); the mask is applied again after propagation and leak closing so neither can write into a field name
    st = _structure.analyse(text, "vocab", [(sp.start, sp.end) for sp in kept if _ruled(sp)]) if o.structure else None
    mask = _unruled_mask(st.mask, [(sp.start, sp.end) for sp in kept if _ruled(sp)]) if st else []
    kept = drop_unsupported(outside_placeholders(text, apply_mask(text, kept, mask)), o)
    merged = [sp for sp in merge_spans(text, kept) if passes_filters(text, sp, o, allow)]
    out = [sp for sp in outside_placeholders(text, apply_mask(text, propagate_spans(text, merged), mask)) if passes_filters(text, sp, o, allow)]
    if mask: out = merge_spans(text, out)
    out = close_leaks(text, out, o, allow)
    # the mask must not re-open a leak: a value still redacted anywhere is redacted at every occurrence, field names
    # included ("merchant" flagged as a value also covers the "merchant" key)
    if mask: out = close_leaks(text, apply_mask(text, out, mask), o, allow)
    out = apply_terms(text, out, o.custom_terms, o.allow_terms)
    if st:
        out = apply_roles(out, st, o.institution_ids)
        # "keep" leaves institution slots visible only for values not redacted anywhere else (zero-leak invariant)
        if o.institution_ids == "keep": out = close_leaks(text, out, o, allow)
    if o.keep_last4: out = keep_last4(text, out)
    res = []
    for sp in out:
        s, e = trim_bounds(text, sp.start, sp.end)
        if e > s: sp.start, sp.end = s, e; res.append(sp)
    return res

def spans_json(spans: list[Span]) -> list[dict]:
    return [asdict(s) for s in spans]
