"""H13 (EXP-005) guardrails: obfuscated emails, wrapped / spaced identifiers, name variants. Synthetic strings only."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from redactd import rules
from redactd.post import name_variants, nickname_variants

def ids(t):
    return [(t[s:e], rid) for s, e, _, rid in rules.detect_detailed(t) if rid in rules.H13_RULE_IDS]

def test_obfuscated_email_is_one_span():
    for v in ("jane.doe AT EXAMPLE.COM", "jd[at]mail[dot]co[dot]uk", "jane dot doe at example dot com", "jo (at) example.org"):
        assert ids(f"write to {v}, thanks") == [(v, "email_obfuscated")], v

def test_obfuscated_email_rejects_prose():
    for t in ("he works at Acme.com today", "a at b dot com", "meet at noon dot", "x (at) y"):
        assert ids(t) == [], t

def test_uk_nino_shape_and_exclusions():
    assert ids("NI AB 12 3\n4 56 C ok") == [("AB 12 3\n4 56 C", "uk_nino")]
    assert ids("NI AB123456C ok") == [("AB123456C", "uk_nino")]
    for bad in ("QQ123456C", "BG123456A", "GB123456A", "AB123456E", "AO123456A"):
        assert ids(f"x {bad} y") == [], bad

def test_wrapped_ssn():
    assert ids("SSN 123-45\n-6789.") == [("123-45\n-6789", "ssn_wrapped")]
    assert ids("ref 123456789\n987654321") == []    # no wrap-tolerant card rule: it joined separate numeric lines (EXP-005)

def test_spaced_phone_needs_ten_single_digits():
    assert ids("call 0 7 7 0 0 9 0 0 1 2 3 now") == [("0 7 7 0 0 9 0 0 1 2 3", "phone_spaced")]
    assert ids("1 2 3 4 5 6 7 8 9 10") == [] and ids("1 2 3 4 5 6 7 8 9") == []

def test_last_first_and_dotted_initials():
    v = [s for s, _ in name_variants("Doe, Jane")]
    assert {"JD", "J.D.", "J. D.", "J. Doe"} <= set(v)
    assert {"J.D.", "J. D."} <= {s for s, _ in name_variants("Jane Doe")}

def test_nickname_prefixes():
    n = nickname_variants("Katherine Smith")
    assert {"Kat", "Kathy", "Katie"} <= set(n) and "Katherine" not in n
    assert nickname_variants("Jane Doe") == [] and nickname_variants("Katherine") == []   # short given name / one part
