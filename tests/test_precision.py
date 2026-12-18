"""Model-only findings with an implausible shape are dropped; anything a rule supports is kept (redactd/post.py implausible)."""
from redactd.post import Span, finalize

def kept(text, value, typ, source="distilled", nth=1):
    i = -1
    for _ in range(nth): i = text.index(value, i + 1)
    fin = finalize(text, [Span(i, i + len(value), typ, source, 0.99, typ, [], [source])])
    return any(s.start <= i and s.end >= i + len(value) for s in fin)

def test_demographic_needs_a_cue():
    assert not kept("Employment status: full-time", "Employment status", "DEMOGRAPHIC")
    assert not kept("Enter the customer id below", "customer id", "DEMOGRAPHIC")
    for v in ["full-time", "registered nurse", "Cardiologist", "O+", "Hispanic", "Lutheran", "bachelor's degree", "34 years old", "M.O.P.", "metformin"]:
        assert kept(f"Patient notes: {v} here", v, "DEMOGRAPHIC"), v

def test_party_role_defined_terms_are_kept():
    assert kept('the "Distributor" shall pay', "Distributor", "DEMOGRAPHIC")

def test_date_needs_a_digit_month_or_time_word():
    assert not kept("IN WITNESS WHEREOF the parties", "IN WITNESS WHEREOF", "DATE")
    assert not kept("payable within 30 days of notice", "30 days", "DATE")
    for v in ["March", "12/03/2024", "yesterday morning", "a quarter to four"]:
        assert kept(f"seen {v} at the branch", v, "DATE"), v

def test_secret_label_words_dropped_but_lowercase_tokens_kept():
    assert not kept("Card CVV and SWIFT BIC fields", "SWIFT BIC", "SECRET")
    assert not kept("Card CVV field", "CVV", "SECRET")
    assert kept("user sl logged in", "sl", "SECRET")
    assert kept("pin is lll llll llll", "lll llll llll", "SECRET")

def test_lowercase_single_word_org_and_address_dropped():
    assert not kept("we operate in global markets", "global", "ORG")
    assert not kept("the jurisdiction applies", "jurisdiction", "ADDRESS")
    assert kept("We bank with Acme Bank", "Acme Bank", "ORG")

def test_rule_findings_are_never_judged():
    t = "Seen: IN WITNESS WHEREOF"
    i = t.index("IN WITNESS")
    fin = finalize(t, [Span(i, len(t), "DATE", "rules", None, "x", [], ["rules"])])
    assert fin and fin[0].start == i
