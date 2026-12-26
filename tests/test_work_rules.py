"""Rules added from the autotune misses on the work and finance tune splits (all strings are made up)."""
from redactd import rules

def found(text, rid):
    return [text[s:e] for s, e, _, r in rules.detect_detailed(text) if r == rid]

def test_obfuscated_email():
    for t, v in [("Questions → Ana (anaq (at) northwind.com)", "anaq (at) northwind.com"),
                 ("or ana.quill AT NORTHWIND.NET.", "ana.quill AT NORTHWIND.NET"),
                 ("or anaq at northwind dot net. Thanks", "anaq at northwind dot net"),
                 ("or anaq[at]northwind[dot]io.", "anaq[at]northwind[dot]io"),
                 ("or ana dot quill at northwind dot co.", "ana dot quill at northwind dot co")]:
        assert found(t, "email_obfuscated") == [v], t
    for t in ["We arrived at Amazon.com and met at noon.", "We look at this dot com bubble again.",
              "Tickets are sold at box office dot net prices.", "She logged in at portal.acme.io at 9am."]:
        assert found(t, "email_obfuscated") == [], t
    assert found("Look at the plan dot by dot.", "email_obfuscated") == []

def test_wrapped_ssn_and_uk_nino():
    assert found("| 123-45\n-6789 |", "ssn_wrapped") == ["123-45\n-6789"]
    assert found("(NI QQ 12 34 56 C)", "uk_nino") == []                    # Q is never a valid first letter
    assert found("(NI AB 12 34 56 C)", "uk_nino") == ["AB 12 34 56 C"]
    assert found("NI number: AB 12 34 56 C", "uk_nino") == ["AB 12 34 56 C"]
    for t in ["Order ref SW 12 34 56 A shipped.", "Bay CE 10 12 14 A is free.", "Lot MA 123456 B passed QA.",
              "Replace filter PC123456A before Friday.", "Section JK 12 34\n56 C. Contents"]:
        assert found(t, "uk_nino") == [], t                                  # NI-shaped codes without a cue or table cell
    assert found("| AB 12 3\n4 56 D |", "uk_nino") == ["AB 12 3\n4 56 D"]
    assert found("GB 12 34 56 A", "uk_nino") == []                         # GB prefix is not allocated

def test_spaced_phone():
    assert found("my cell 2 4 5 9 3 0 1 8 4 3 if", "phone_spaced") == ["2 4 5 9 3 0 1 8 4 3"]
    assert found("left a voicemail; callback 2 4 5 9 3 0 1 8 4 3", "phone_spaced") == ["2 4 5 9 3 0 1 8 4 3"]
    for t in ["count 1 2 3 4 5 6 7 8 9 10 ok", "Survey item scores: 4 5 3 4 5 4 4 3 5 4 (n=10).", "A = [1 0 0 0 1 0 0 0 1 0 0 1]",
              "Votes per round: 3 7 2 9 4 4 1 8 6 5 2", "Seat map row C: 1 1 0 1 0 0 1 1 1 0"]:
        assert found(t, "phone_spaced") == [], t                             # scores, counts and 0/1 rows

def test_chat_handle_action_owner_signoff():
    assert found("\n09:06 ana.q: +1\n12:30 pm: lunch", "chat_handle") == ["ana.q"]
    t = "\nActions\n  C.M.: draft budget\n  TB: follow up hiring\nRE: the plan\nSSN: 123"
    assert found(t, "action_owner") == ["C.M.", "TB"]
    assert found("\n> \n> N.I.\n> Sent from my iPhone", "signoff_name") == ["N.I."]
    assert found("\n\nR.S.\n\n> On May 10, 2026, Ana wrote:", "signoff_name") == ["R.S."]
    assert found("\nThanks for this.\nSent from my iPhone", "signoff_name") == []

def test_surname_first_names():
    assert found("| Quill, Ana    | Recruiter |", "listed_surname_first") == ["Quill, Ana"]
    assert found("To: Quill, Ana\n", "listed_surname_first") == ["Quill, Ana"]
    assert found("Paris, France is nice", "listed_surname_first") == []
    assert found("- Per Quill, Ana-li, the new joiner starts", "per_surname_first") == ["Quill, Ana-li"]
    assert found("Per Section, Clause 4", "per_surname_first") == []

def test_cvv_and_caps_street():
    assert found("K1|Ana Quill|4111111111111111|11/29|525|28801", "cvv_after_expiry") == ["525"]
    assert found("ACCOUNT HOLDER  ANA QUILL\n42 KINGFISHER CLOSE\nKALAMAZOO", "street_caps") == ["42 KINGFISHER CLOSE"]
    assert found("PAGE 2 OF 3 ST", "street_caps") == []
