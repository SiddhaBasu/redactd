"""B13 guardrail fixtures for the H4 scanner (synthetic strings only). Run: python -m pytest -q research/h4/test_h4_structure.py"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))
import structure as S
from post_h4 import finalize_h4, H4
from redactd.post import Span, Options
from redactd import rules

def masked(st, text, sub):
    i = text.index(sub); return any(a < i + len(sub) and i < b for a, b in st.mask)

def rule_spans(t): return [(s, e) for s, e, *_ in rules.detect_detailed(t)]

def test_email_header_angle_brackets_not_xml():
    t = "From: Jane Doe <jane@x.io>\nTo: Raj Patel <raj@y.org>\nCc: <Ana Lima>\n\nHi both, see below."
    st = S.analyse(t, rule_spans=rule_spans(t)); assert st.mask == [] and "xml" not in st.fmt

def test_html_text_never_masked():
    t = "<html><body><table><tr><td>John Smith</td><td>Leeds</td></tr><tr><td>Ann Bell</td><td>York</td></tr></table></body></html>"
    for v in ("vocab", "uses2"):
        st = S.analyse(t, v); assert not masked(st, t, "John Smith") and not masked(st, t, "Ann Bell")

def test_person_named_element_not_masked_by_vocab():
    t = "<?xml version='1.0'?><Doc><JaneDoe>1</JaneDoe><Nm>x</Nm><Amt>2</Amt></Doc>"
    st = S.analyse(t, "vocab"); assert not masked(st, t, "JaneDoe") and masked(st, t, "<Nm>")

def test_person_named_json_key_vocab_vs_uses2():
    t = '{"Jane Doe": {"amount": 5}, "currency": "EUR"}'
    assert not masked(S.analyse(t, "vocab"), t, "Jane Doe")
    assert masked(S.analyse(t, "vocab"), t, '"amount"')
    assert not masked(S.analyse(t, "uses2"), t, "Jane Doe")          # used once: stays visible to the model

def test_headerless_csv_first_row_is_data():
    t = "Jane Doe,jane@x.io,555-201-3344\nRaj Patel,raj@y.org,555-201-9876\nAna Lima,ana@z.net,555-201-1111\n"
    st = S.analyse(t, "uses2", rule_spans(t)); assert not masked(st, t, "Jane Doe")

def test_csv_header_masked():
    t = "name,email,amount\nJane Doe,jane@x.io,10\nRaj Patel,raj@y.org,12\nAna Lima,ana@z.net,9\n"
    st = S.analyse(t, "vocab", rule_spans(t)); assert masked(st, t, "amount") and not masked(st, t, "Jane Doe")

def test_fix_tag_only_value_untouched():
    t = "8=FIX.4.4|35=8|448=AB12CD34|447=D|452=3|10=000|"
    st = S.analyse(t); assert masked(st, t, "448=") and not masked(st, t, "AB12CD34")
    assert S.role_at(st, t.index("AB12"), t.index("AB12") + 8) == "party"

def test_swift_subfield_value_kept_after_trim():
    t = "{1:F01BANKDEFFAXXX0000000000}{4:\n:20:REF1\n:86:105?20SEPA?32JOHN DOE?30BANKDEFF\n-}"
    raw = [Span(t.index("32JOHN"), t.index("32JOHN") + len("32JOHN DOE"), "SECRET", "distilled", 0.9, "password", [], ["distilled"])]
    out = finalize_h4(t, raw, Options(), H4(mask=True))
    assert any(t[s.start:s.end] == "JOHN DOE" for s in out)

def test_rule_span_inside_mask_survives():
    t = '{"jane@x.io": {"amount": 1}, "currency": "EUR", "status": "ok"}'
    raw = [Span(s, e, ty, "rules", None, rid, [], ["rules"]) for s, e, ty, rid in rules.detect_detailed(t)]
    out = finalize_h4(t, raw, Options(), H4(mask=True))
    assert any("jane@x.io" in t[s.start:s.end] for s in out)

def test_malformed_xml_role_unknown():
    t = "<?xml version='1.0'?><Document><CdtrAgt><FinInstnId><Nm>Some Bank</Nm></FinInstnId>"   # CdtrAgt never closed
    st = S.analyse(t); i = t.index("Some Bank"); assert S.role_at(st, i, i + 9) == "unknown"

def test_role_tables():
    t = ("<?xml version='1.0'?><Document><Dbtr><Nm>Ana Lima</Nm></Dbtr><DbtrAgt><FinInstnId><Nm>Kestrel Bank</Nm></FinInstnId></DbtrAgt>"
         "<RmtInf><Ustrd>pay Ana</Ustrd></RmtInf></Document>")
    st = S.analyse(t)
    r = lambda v: S.role_at(st, t.index(v), t.index(v) + len(v))
    assert r("Ana Lima") == "party" and r("Kestrel Bank") == "institution" and r("pay Ana") == "unknown"

def test_keep_never_drops_party_or_unknown():
    t = "<?xml version='1.0'?><Document><Dbtr><Nm>Ana Lima</Nm></Dbtr><CdtrAgt><FinInstnId><Nm>Kestrel Bank</Nm></FinInstnId></CdtrAgt></Document>"
    raw = [Span(t.index(v), t.index(v) + len(v), "NAME", "distilled", 0.9, "name", [], ["distilled"]) for v in ("Ana Lima", "Kestrel Bank")]
    out = {t[s.start:s.end]: s.type for s in finalize_h4(t, raw, Options(), H4(mask=True, roles=True, institution_ids="keep"))}
    assert out == {"Ana Lima": "NAME"}
    out = {t[s.start:s.end]: s.type for s in finalize_h4(t, raw, Options(), H4(mask=True, roles=True))}
    assert out == {"Ana Lima": "NAME", "Kestrel Bank": "ORG"}

def test_linear_time():
    for t in ("<" * 200_000, "<a " * 100_000, '{"' + "\\\"" * 100_000, "a,b,c\n" * 60_000, ":20:" * 100_000,
              "8=FIX" + "|1=" * 100_000, "UNA" + "?'" * 100_000, "<a>" * 50_000 + "</a>" * 50_000, "<a>" * 50_000 + "</b>" * 50_000, ("<a><b>" * 25_000) + "</a>" * 25_000):
        t0 = time.perf_counter(); S.analyse(t, "uses2"); assert time.perf_counter() - t0 < 5, t[:10]

def test_vocab_export_not_stale():
    import json, os
    p = os.path.join(os.path.dirname(S.__file__), "structure_vocab.json")
    assert json.load(open(p)) == S.export_vocab(), "structure_vocab.json is stale: run python research/h4/structure.py --export"

def test_ts_parity_fixtures():
    import shutil, subprocess, sys, os
    if not shutil.which("node"): import pytest; pytest.skip("node not installed")
    here = os.path.dirname(S.__file__)
    r = subprocess.run([sys.executable, os.path.join(here, "parity_structure.py"), "--sets", "--fuzz", "500"], capture_output=True, text=True)
    assert r.returncode == 0 and "PARITY PASS" in r.stdout, r.stdout[-400:]
