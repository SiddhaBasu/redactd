"""A4: the Python and TypeScript pipelines must return identical spans.

Runs redactd.rules + redactd.post.finalize + vault.redact (Python) and lib/rules.ts + lib/redact.ts (Node) on every
fixture and every eval document and compares: rule spans, final spans (after merge / filters / propagation), the
rendered output, the leak check and the structure scanner (redactd/structure.py vs lib/structure.ts: formats, markup
mask, role regions). Gold spans stand in for model output so the merge and coreference code is
exercised with realistic names. Also checks that rules.generated.json is up to date.

Intentional differences: none. (Python offsets are code points, JS offsets are UTF-16; the Node script converts.)
"""
import glob, json, os, shutil, subprocess, sys, tempfile
import pytest
ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
from redactd import rules, structure
from redactd.coarse import COARSE
from redactd.post import Span, Options, finalize
from redactd.vault import redact, leak_check

EXTRA = [  # hand-written edge cases: astral characters, non-breaking spaces, odd whitespace, coreference forms
    "Pay 😀 John Smith 💳 4111 1111 1111 1111 then call +44 20 7946 0958 😀😀 IBAN GB82 WEST 1234 5698 7654 32.",
    "Name: Priya Raman SSN 123-45-6789 ZIP 83702\nP. Raman / PR / RAMAN / Raman’s / praman42 / priya.raman@x.io",
    "Mr. Art Banks wrote the Article. ART BANKS. Bill to: Bill Stone. BILL STONE's bill. FY2025, Q3 2025, the SEC and Acme Bank.",
    "acct ending 4471; card ****4471; XXXX-XXXX-XXXX-4471; last four 4471; password: hunter2\ttab\x0bvt\x1cfs 90210",
    "", "\n", "x",
    # structured formats (redactd/structure.py): markup names masked, institution slots
    '<?xml version="1.0"?><Document><PmtInf><Dbtr><Nm>Jane Doe</Nm></Dbtr><DbtrAgt><FinInstnId><Nm>Ann Bell</Nm><BICFI>ABCDUS33</BICFI></FinInstnId></DbtrAgt><Cdtr><Nm>Zoë Ünal 😀</Nm></Cdtr></PmtInf></Document>',
    '{"employee": {"name": "Jane Doe", "account": "12345678"}, "employer": {"name": "Ann Bell"}, "amount": 12.5}',
    "{1:F01ABCDUS33AXXX}{2:I103}{4:\n:20:REF\n:50K:/12345678\nJANE DOE\n:57A:ABCDGB22\n:59:/87654321\nANN BELL\n:86:?20x?32JOHN DOE?30ABCDUS33\n-}",
    "8=FIX.4.4\x01448=Jane Doe\x01452=3\x01448=Ann Bell\x01452=1\x01",
    "name,email,amount\nJane Doe,jane@x.io,1\nAnn Bell,ann@x.io,2\nBo Li,bo@x.io,3\n",
    # field typing (EXP-004): NACHA fixed positions (PPD and CCD batches), EDIFACT NAD / FII / CTA with a release character
    "101 091000019 1234567892612180000A094101" + "DEST BANK NAME".ljust(23) + "ORIGIN CO NAME".ljust(23) + " " * 8 + "\n"
    "5200" + "ACME PAYROLL".ljust(16) + " " * 20 + "1234567890PPDPAYROLL   2612182612180001091000010000001\n"
    "622091000019" + "12345678".ljust(17) + "0000100000" + "EMP001".ljust(15) + "JANE Q DOE".ljust(22) + "  0091000010000001\n"
    "5220" + "ZETA CORP".ljust(16) + " " * 20 + "1234567890CCDVENDOR    2612182612180001091000010000002\n"
    "622091000019" + "87654321".ljust(17) + "0000200000" + "V-17".ljust(15) + "UNAL SUPPLIES".ljust(22) + "  0091000010000002\n"
    "9" + "0" * 93,
    "101 091000019 1234567892612180000A094101" + "DEST BANK NAME".ljust(23) + "ORIGIN CO NAME".ljust(23) + " " * 8 + "\n"
    "622091000019" + "12345678".ljust(17) + "0000100000" + "EMP001".ljust(15) + "Ünal 😀".ljust(22) + "  0091000010000001",
    "UNA:+.? 'UNB+UNOC:3+X+Y'UNH+1+PAYMUL:D:96A:UN'NAD+BY+123::9++O?'Brien Ltd+1 Main St+Springfield+IL+62701+US'"
    "FII+BF+DE89370400440532013000:Jane Doe+DEUTDEFF:25:5::::Some Bank:Frankfurt'CTA+IC+:Bo Li'NAD+BE+++Zoë 😀 Ünal+Rue 1+Lyon'UNZ+1'",
    # H13 (EXP-005): obfuscated emails, wrapped / spaced identifiers, "Last, First" and dotted initials, short given names
    "Mail jane.doe AT EXAMPLE.COM or jd[at]mail[dot]co[dot]uk or jane dot doe at example dot com; he works at Acme.com.",
    "NI: AB 12 3\n4 56 C, QQ123456C, BG123456A, AB123456C. SSN 123-45\n-6789. Card 4111 1111\n1111 1111. Call 0 7 7 0 0 9 0 0 1 2 3 now.",
    "Reviewer: Doe, Jane\nNotes by JD and J.D. and J. D. Katherine Smith joined; Kathy and Katie said hi. Smith, Katherine Ann (KAS).",
    "Name: Jennifer 😀 Lopez. Jenny and Jen agreed. Ünal Öztürk met Ünal. William Brown: Will, Willy, Wil.",
]
OPTION_SETS = [{}, {"keep_last4": True, "custom_terms": ["Project Falcon", "wire"], "allow_terms": ["Royal Bank of Canada"], "exclude_types": ["DATE"]},
               {"org_allowlist": False, "drop_nonpersonal_dates": False}, {"institution_ids": "keep"}, {"structure": False}]
TS_OPTS = {"keep_last4": "keepLast4", "custom_terms": "customTerms", "allow_terms": "allowTerms", "exclude_types": "excludeTypes",
           "org_allowlist": "orgAllowlist", "drop_nonpersonal_dates": "dropNonpersonalDates", "institution_ids": "institutionIds",
           "structure": "structure"}

def docs():
    out = []
    for p in sorted(glob.glob(f"{ROOT}/tests/fixtures/*.txt")):
        out.append({"id": os.path.basename(p), "text": open(p, encoding="utf-8").read(), "raw": []})
    for i, t in enumerate(EXTRA): out.append({"id": f"extra{i}", "text": t, "raw": []})
    limit = int(os.getenv("PARITY_LIMIT", "0"))
    for p in sorted(glob.glob(f"{ROOT}/data/eval/*.jsonl")):
        rows = [json.loads(l) for l in open(p, encoding="utf-8")]
        for r in rows[:limit] if limit else rows:
            raw = [{"start": g["start"], "end": g["end"], "type": COARSE.get(g["label"], "FIN_ID"), "source": "openmed", "score": 0.9,
                    "label": g["label"], "why": [], "sources": ["openmed"]} for g in r["spans"]]
            out.append({"id": r["id"], "text": r["text"], "raw": raw})
    for k, o in enumerate(OPTION_SETS):
        for d in out: d.setdefault("options", {})
    return out

def py(d, o):
    text = d["text"]
    r = [(s, e, t, rid) for s, e, t, rid in rules.detect_detailed(text)]
    raw = [Span(s, e, t, "rules", None, rid, [rules.WHY[rid]], ["rules"]) for s, e, t, rid in r] + \
          [Span(x["start"], x["end"], x["type"], x["source"], x["score"], x["label"], [], ["openmed"]) for x in d["raw"]]
    fin = finalize(text, raw, Options(**o))
    st = structure.analyse(text, "vocab", [(s, e) for s, e, *_ in r]); fs = structure.field_spans(text)
    out, vault = redact(text, [(s.start, s.end, s.type) for s in fin])
    return {"id": d["id"], "rules": [list(x) for x in r], "final": [[s.start, s.end, s.type, s.label] for s in fin], "output": out,
            "leaks": len(leak_check(out, vault)), "structure": [st.fmt, [list(x) for x in st.mask], [list(x) for x in st.regions], [list(x) for x in fs]]}

def test_generated_spec_is_current():
    assert open(rules.SPEC_PATH).read() == rules.spec_text(), "run `python -m redactd.rules --export`"

def test_structure_spec_is_current():
    assert open(structure.SPEC_PATH, encoding="utf-8").read() == structure.spec_text(), "run `python -m redactd.structure --export`"
    if os.path.exists(structure.DICTIONARY_PATH):
        assert open(structure.VOCAB_PATH, encoding="utf-8").read() == structure.vocab_text(structure.vocab_from_dictionary()), \
            "run `python -m redactd.structure --from-dictionary`, then --export"

@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
@pytest.mark.parametrize("k", range(len(OPTION_SETS)))
def test_python_and_typescript_agree(k):
    o = OPTION_SETS[k]; ds = docs()
    if k: ds = ds[:len(EXTRA) + 1] + ds[len(EXTRA) + 1::7]     # option variants on a sample; defaults on everything
    with tempfile.TemporaryDirectory() as tmp:
        with open(f"{tmp}/in.jsonl", "w", encoding="utf-8") as f:
            for d in ds: f.write(json.dumps({**d, "options": {TS_OPTS[a]: b for a, b in o.items()}}) + "\n")
        subprocess.run(["node", "--experimental-strip-types", "--no-warnings", "scripts/parity.ts", f"{tmp}/in.jsonl", f"{tmp}/out.jsonl"],
                       cwd=f"{ROOT}/apps/web", check=True)
        js = [json.loads(l) for l in open(f"{tmp}/out.jsonl", encoding="utf-8")]
    assert len(js) == len(ds)
    bad = []
    for d, j in zip(ds, js):
        p = py(d, o)
        for field in ("rules", "final", "output", "leaks", "structure"):
            if p[field] != j[field]:
                diff = ""
                if field in ("rules", "final"):
                    a, b = {tuple(x) for x in p[field]}, {tuple(x) for x in j[field]}
                    diff = f" only-python={sorted(a - b)[:3]} only-ts={sorted(b - a)[:3]}"   # offsets and labels only, never text
                bad.append(f"{d['id']}:{field}{diff}")
    assert not bad, f"{len(bad)} mismatches, first: {bad[:8]}"
