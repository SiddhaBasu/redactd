"""Synthetic fixtures for the H4b field typer (no dev data)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fields import field_spans

def vals(t, which="all"): return {t[a:b]: (ty, lab) for a, b, ty, lab in field_spans(t, which)}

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
    assert field_spans("hello\n6" + " " * 80) == []

def test_edifact_nad_fii_cta_with_release_char():
    t = ("UNA:+.? 'UNB+UNOC:3+X+Y'NAD+BY+123::9++O?'Brien Ltd+1 Main St+Springfield+IL+62701+US'"
         "FII+BF+DE89370400440532013000:Jane Doe+DEUTDEFF:25:5::::Some Bank:Frankfurt'CTA+IC+:Bo Li'UNZ+1'")
    v = vals(t)
    assert v["O?'Brien Ltd"][0] == "NAME" and v["1 Main St"][0] == "ADDRESS" and v["Springfield"][0] == "ADDRESS"
    assert v["IL"][0] == "ADDRESS" and "62701" not in v            # no letters: left to the rules / model
    assert v["Jane Doe"][0] == "NAME" and v["Some Bank"][0] == "ORG" and v["Frankfurt"][0] == "ADDRESS" and v["Bo Li"][0] == "NAME"

def test_non_edifact_untouched():
    assert field_spans("NAD+BY+++Some Name+Street'") == []
