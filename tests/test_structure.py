"""Structure scanner guardrails (redactd/structure.py + its wiring in post.finalize). Synthetic strings only.
Python/TypeScript parity of the scanner is in test_rule_parity.py."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from redactd import structure as S
from redactd.post import Span, Options, finalize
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
    out = finalize(t, raw, Options())
    assert any(t[s.start:s.end] == "JOHN DOE" for s in out)

def test_rule_span_inside_mask_survives():
    t = '{"jane@x.io": {"amount": 1}, "currency": "EUR", "status": "ok"}'
    raw = [Span(s, e, ty, "rules", None, rid, [], ["rules"]) for s, e, ty, rid in rules.detect_detailed(t)]
    out = finalize(t, raw, Options())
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
    out = {t[s.start:s.end]: s.type for s in finalize(t, raw, Options(institution_ids="keep"))}
    assert out == {"Ana Lima": "NAME"}
    out = {t[s.start:s.end]: s.type for s in finalize(t, raw, Options())}
    assert out == {"Ana Lima": "NAME", "Kestrel Bank": "ORG"}

def test_linear_time():
    for t in ("<" * 200_000, "<a " * 100_000, '{"' + "\\\"" * 100_000, "a,b,c\n" * 60_000, ":20:" * 100_000,
              "8=FIX" + "|1=" * 100_000, "UNA" + "?'" * 100_000, "<a>" * 50_000 + "</a>" * 50_000, "<a>" * 50_000 + "</b>" * 50_000, ("<a><b>" * 25_000) + "</a>" * 25_000):
        t0 = time.perf_counter(); S.analyse(t, "uses2"); assert time.perf_counter() - t0 < 5, t[:10]

def test_structure_off_is_the_old_chain():
    t = "<Document><Dbtr><Nm>Jane Doe</Nm></Dbtr><DbtrAgt><Nm>Ann Bell</Nm></DbtrAgt><Amt>1</Amt></Document>"
    raw = [Span(t.index("Nm"), t.index("Jane") + 8, "NAME", "distilled", 0.9, "first_name", [], ["distilled"]),
           Span(t.index("Ann"), t.index("Ann") + 8, "NAME", "distilled", 0.9, "first_name", [], ["distilled"])]
    off = {t[s.start:s.end]: s.type for s in finalize(t, raw, Options(structure=False))}
    on = {t[s.start:s.end]: s.type for s in finalize(t, raw, Options())}
    assert "Ann Bell" in off and off["Ann Bell"] == "NAME" and on["Ann Bell"] == "ORG"
    assert "Jane Doe" in on and on["Jane Doe"] == "NAME" and not any("Nm" in k for k in on)


# ---------------------------------------------------------------- field typing (EXP-004), synthetic fixtures
def vals(t, which="all"): return {t[a:b]: (ty, lab) for a, b, ty, lab in S.field_spans(t, which)}

def nacha_doc(sec="PPD"):
    h = "101 091000019 123456789" + "2612180000A094101" + "DEST BANK NAME".ljust(23) + "ORIGIN CO NAME".ljust(23) + " " * 8
    b = "5200" + "ACME PAYROLL".ljust(16) + " " * 20 + "1234567890" + sec + "PAYROLL   " + "261218" + "261218" + "   1091000010000001"
    e = "622" + "09100001" + "9" + "12345678".ljust(17) + "0000100000" + "EMP001".ljust(15) + "JANE Q DOE".ljust(22) + "  0" + "091000010000001"
    return "\n".join([h, b, e, "9" + "0" * 93])

def test_nacha_fields_and_sec():
    v = vals(nacha_doc())
    assert v["DEST BANK NAME"][0] == "ORG" and v["ORIGIN CO NAME"][0] == "ORG" and v["ACME PAYROLL"][0] == "ORG"
    assert v["JANE Q DOE"] == ("NAME", "nacha_individual_name")
    assert vals(nacha_doc("CCD"))["JANE Q DOE"][0] == "ORG"
    assert not any(k.strip() == "" or k.isdigit() for k in v)

def test_not_nacha_without_header():
    assert S.field_spans("hello\n6" + " " * 80) == []

def test_edifact_nad_fii_cta_with_release_char():
    t = ("UNA:+.? 'UNB+UNOC:3+X+Y'NAD+BY+123::9++O?'Brien Ltd+1 Main St+Springfield+IL+62701+US'"
         "FII+BF+DE89370400440532013000:Jane Doe+DEUTDEFF:25:5::::Some Bank:Frankfurt'CTA+IC+:Bo Li'UNZ+1'")
    v = vals(t)
    assert v["O?'Brien Ltd"][0] == "NAME" and v["1 Main St"][0] == "ADDRESS" and v["Springfield"][0] == "ADDRESS"
    assert v["IL"][0] == "ADDRESS" and "62701" not in v            # no letters: left to the rules / model
    assert v["Jane Doe"][0] == "NAME" and v["Some Bank"][0] == "ORG" and v["Frankfurt"][0] == "ADDRESS" and v["Bo Li"][0] == "NAME"

def test_non_edifact_untouched():
    assert S.field_spans("NAD+BY+++Some Name+Street'") == []

def test_field_findings_are_rule_backed_in_finalize():
    t = "UNA:+.? 'UNB+UNOC:3+X+Y'NAD+BY+++Acme Ltd+1 Main St+Springfield++62701'UNZ+1'"
    out = {t[s.start:s.end]: s for s in finalize(t, [], Options())}
    assert out["Springfield"].type == "ADDRESS" and out["Springfield"].source == "rules" and "structure" in out["Springfield"].sources
    assert not any(t[s.start:s.end] == "Springfield" for s in finalize(t, [], Options(structure=False)))
