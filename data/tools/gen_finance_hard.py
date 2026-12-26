"""FINANCE pack v2 (HARD), DEV split. Templates + seeded random values, no LLM.

    python data/tools/gen_finance_hard.py   -> data/eval/dev_finance_hard.jsonl (200 docs, seed 20261221)

Harder than dev_finance_v2: payment instructions in colleagues' free text, account numbers and IBANs wrapped across
lines, people under several forms (nicknames, initials, "Last, First"), obfuscated contacts, OCR-scanned statements
and tax forms, names inside SWIFT :70: / ISO 20022 <Ustrd> remittance text, Indian PAN / Aadhaar and EU IDs and
addresses, international phones, and look-alike traps that are NOT gold (ISINs, SSN- or card-shaped product codes,
order and invoice numbers, card networks and public companies, eponyms, generic roles). Policy:
research/data/DATASHEET.md. The held-out twin is a separate generator on claude/research-heldout.
"""
from __future__ import annotations
import datetime as dt, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth_common import *  # noqa: F401,F403
from synth_common import ROOT
from synth_hard import *  # noqa: F401,F403

SEED = 20261221; SPLIT = "dev"
BANKS = ["First Larkfield Bank", "Harbourline Savings", "Copper Valley Credit Union", "Granite Trust Bank", "Meadowgate National Bank"]

def who(rng, P, dom=None): return Ident(Person(rng, P, dom), rng, dom)
def DT(rng, style=None):
    x = rand_date(rng, 2026, 2027); return (fmt_date(x, style) if style else any_date(rng, x), "date")

def gen_payment_email(rng, P):
    co = rng.choice(P.company); dom = company_domain(co, rng); a, b, v = who(rng, P, dom), who(rng, P, dom), who(rng, P); d = Doc()
    d.t("Subject: urgent – supplier payment today\n\n"); b.mention(d, rng, ("first", "nick")); d.t(",\n\nCan you push the wire for "); d.v(rng.choice(P.company), "company")
    d.t(f" before cut-off? It's {trap_code(rng)} (not the {trap_code(rng)} one). Their details changed last week — new IBAN is\n")
    put_split(d, iban(rng, grouped=True), "iban", rng); d.t("\nBIC "); d.v(bic(rng), "swift_bic"); d.t(", beneficiary "); v.mention(d, rng, ("upper", "full"))
    d.t(".\n\nAlso reimburse "); v.mention(d, rng, ("nick", "first")); d.t(" for the conference — personal acct ending "); d.v(acct(rng, 4, 4), "account_number"); d.t(" at ")
    d.v(rng.choice(BANKS), "company"); d.t(", routing "); d.v(aba(rng), "bank_routing_number"); d.t(f". Use {trap_tool(rng)}, not the corporate {rng.choice(['Visa', 'Amex', 'Mastercard'])}.\n\n")
    if rng.random() < 0.5: d.t("If the bank calls, my mobile is "); d.v(spaced_phone(rng), "phone_number"); d.t(f" — {trap_role(rng)} knows.\n\n")
    a.mention(d, rng, ("first", "init")); d.t("\n\n> On "); d.v(fmt_date(rand_date(rng, 2026, 2027), "short"), "date"); d.t(", "); v.mention(d, rng, ("full",)); d.t(" <"); d.v(obfuscated_email(v.p, company_domain(rng.choice(P.company), rng), rng), "email"); d.t("> wrote:\n> please note our bank change, ref "); d.t(trap_code(rng)); d.t("\n")
    return "payment_message", d

def gen_scanned_statement(rng, P):
    p = who(rng, P); a = Address(rng, P); d = Doc(); bank = rng.choice(BANKS)
    d.t("--- page 1 of 2 (scanned) ---\n"); d.v(bank.upper(), "company"); d.t("\nACCOUNT HOLDER  "); p.mention(d, rng, ("upper",)); d.t("\n"); d.v(a.street.upper(), "street_address"); d.t("\n")
    d.v(a.city.upper(), "city"); d.t(" "); d.v(a.state, "state"); d.t(" "); d.v(a.zip, "postcode"); d.t("\nACCOUNT NO.  "); d.v(acct(rng, 10, 12), "account_number"); d.t("\n\n")
    x = rand_date(rng, 2026, 2027); bal = rng.uniform(500, 9000)
    for _ in range(rng.randint(6, 10)):
        x += dt.timedelta(days=rng.randint(1, 4)); q = who(rng, P); k = rng.randint(0, 4)
        amt = rng.uniform(1200, 4800) if k == 4 else rng.uniform(20, 600) if k == 1 else -rng.uniform(10, 900); bal += amt
        d.v(f"{x.month:02d}/{x.day:02d}", "date"); d.t(" ")
        if k == 0: d.t("ONLINE TRANSFER TO "); q.mention(d, rng, ("upper",)); d.t(" REF #"); d.t(str(rng.randint(10**9, 10**10)))
        elif k == 1: d.t("ZELLE FROM "); d.v(q.p.first.upper(), "first_name"); d.t(" ON "); d.v(f"{x.month:02d}/{x.day:02d}", "date"); d.t(" CONF# "); d.t(serial(rng))
        elif k == 2: d.t(f"{rng.choice(['VISA', 'MASTERCARD'])} PURCHASE {rng.choice(['AMAZON MKTPLACE', 'SHELL OIL', 'APPLE.COM/BILL', 'UBER TRIP'])}")
        elif k == 3: d.t("CHECK "); d.t(str(rng.randint(1000, 1999))); d.t(" PAID TO "); q.mention(d, rng, ("upper",))
        else: d.t("PAYROLL "); d.v(rng.choice(P.company).upper(), "company"); d.t(" PPD ID: "); d.t(str(rng.randint(10**9, 10**10)))
        d.t(f"   {amt:,.2f}   {bal:,.2f}\n")
    d.t("--- page 2 of 2 ---\nFor questions call 1-800-" + f"{rng.randint(200, 999)}-{rng.randint(1000, 9999)}\n")
    return "bank_statement", d

def gen_kyc_intl(rng, P):
    p = who(rng, P); d = Doc(); kind = rng.choice(["IN", "EU"])
    d.t("Client onboarding checklist (wealth desk)\nClient: "); p.mention(d, rng, ("lastfirst", "full")); d.t("   RM: "); rm = who(rng, P); rm.mention(d, rng, ("init", "initlast")); d.t("\n")
    d.t("DOB: "); d.v(fmt_date(p.p.dob, rng.choice(["eu", "dot", "dmy"])), "date_of_birth"); d.t("\n")
    if kind == "IN":
        flat, city, pc, state = in_addr(rng, SPLIT)
        d.t("PAN: "); d.v(pan(rng), "tax_id"); d.t("  Aadhaar (masked): "); d.v(f"XXXX XXXX {rng.randint(1000, 9999)}", "national_id"); d.t("\nAddress: "); d.v(flat, "street_address"); d.t(", "); d.v(city, "city"); d.t(" – "); d.v(pc, "postcode"); d.t("\n")
        d.t("Phone: "); d.v(f"+91 {rng.randint(70000, 99999)} {rng.randint(10000, 99999)}", "phone_number"); d.t("\nNRE a/c: "); d.v(acct(rng, 12, 15), "account_number"); d.t("  IFSC "); d.v(f"{rng.choice(['HDFC', 'ICIC', 'SBIN'])}0{rng.randint(100000, 999999)}", "bank_routing_number")
    else:
        st, pc, city, ctry = eu_addr(rng, SPLIT)
        d.t("Steuer-ID: "); d.v(de_taxid(rng), "tax_id"); d.t("  ID card: "); d.v(f"{rng.choice('LMNPT')}{rng.randint(10**7, 10**8)}{rng.choice('CFGH')}", "national_id"); d.t("\nAddress: ")
        d.v(st, "street_address"); d.t(", "); d.v(pc, "postcode"); d.t(" "); d.v(city, "city"); d.t(", "); d.v(ctry, "country"); d.t("\nPhone: "); d.v(intl_phone(rng), "phone_number"); d.t("\nIBAN: "); d.v(iban(rng, rng.choice(["DE", "FR", "NL", "ES"])), "iban")
    d.t("\nEmail: "); d.v(obfuscated_email(p.p, "gmail.com", rng) if rng.random() < 0.3 else p.p.personal_email, "email"); d.t("\nSource of wealth: sale of family business ("); d.v(rng.choice(P.company), "company")
    d.t(f"), {rng.choice(['2019', '2021', '2023'])}.\nPEP check: negative ({trap_tool(rng)} screening, {trap_code(rng)})\nNotes: "); p.mention(d, rng, ("first", "nick")); d.t(" prefers WhatsApp; spouse "); s = who(rng, P); s.mention(d, rng, ("full",)); d.t(" is joint holder.\n")
    return "kyc_form", d

def gen_loan_notes(rng, P):
    b, c = who(rng, P), who(rng, P); d = Doc(); emp = rng.choice(P.company)
    d.t("Underwriter notes — file "); d.t(f"LN-{rng.randint(10**5, 10**6)}"); d.t("\n\nBorrower "); b.mention(d, rng, ("full",)); d.t(" (SSN ending "); d.v(b.p.ssn[-4:], "ssn"); d.t(") works at "); d.v(emp, "company")
    d.t(" as a "); d.v(rng.choice(TITLES), "occupation"); d.t(". VOE: spoke with "); h = who(rng, P); h.mention(d, rng, ("first", "full")); d.t(" in HR on "); d.v(spaced_phone(rng), "phone_number"); d.t(", confirmed start "); d.v(*DT(rng)); d.t(".\n")
    d.t("Co-borrower "); c.mention(d, rng, ("full",)); d.t(" ('"); c.mention(d, rng, ("nick",)); d.t("' on the bank statements) has a gap in employment "); d.v(*DT(rng)); d.t("–"); d.v(*DT(rng)); d.t(". ")
    b.mention(d, rng, ("initlast", "first")); d.t(f" explained it was a sabbatical. Large deposit of ${money(rng, 5000, 60000)} on "); d.v(*DT(rng)); d.t(" traced to a gift from "); g = who(rng, P); g.mention(d, rng, ("full",))
    d.t(" (gift letter received; donor acct "); put_split(d, acct(rng, 10, 12), "account_number", rng); d.t(").\n")
    d.t(f"DTI {rng.randint(28, 45)}%, LTV {rng.randint(60, 95)}%. Property: "); a = Address(rng, P); put_address(d, a); d.t(f". Appraisal by {trap_role(rng)}; flood cert {trap_code(rng)}.\n")
    d.t("Conditions: 2 most recent paystubs, signed 4506-C. — "); u = who(rng, P); u.mention(d, rng, ("init",)); d.t("\n")
    return "loan_application", d

def gen_client_chat(rng, P):
    c, adv = who(rng, P), who(rng, P); d = Doc(); t = dt.datetime.combine(rand_date(rng, 2026, 2027), dt.time(rng.randint(8, 15), rng.randint(0, 59)))
    d.t("Secure message thread — client portal\n")
    cl = [lambda: (d.t("Hi "), adv.mention(d, rng, ("first",)), d.t(f", can you sell half my {rng.choice(['AAPL', 'MSFT', 'VTI', 'NVDA'])}? ISIN US{rng.randint(10**9, 10**10 - 1)} if you need it")),
          lambda: (d.t("yes. also my wife "), d.v(who(rng, P).nick, "first_name"), d.t(" wants to open a Roth, her SSN is "), d.v(ssn(rng), "ssn"), d.t(" — is this chat safe?")),
          lambda: (d.t("new address btw: "), d.v(f"{rng.randint(2, 999)} {rng.choice(P.street)}", "street_address"), d.t(" apt "), d.t(str(rng.randint(1, 30))), d.t(", "), d.v(rng.choice(P.city)[0], "city")),
          lambda: (d.t("thx "), adv.mention(d, rng, ("nick", "init")))]
    ad = [lambda: (d.t("Sure. Confirming account "), d.v(f"{rng.randint(1000, 9999)}-{rng.randint(1000, 9999)}", "account_number"), d.t(" (individual), not the joint one with "), d.v(who(rng, P).p.first, "first_name"), d.t("?")),
          lambda: (d.t("Please don't send SSNs here; call me on "), d.v(adv.p.phone, "phone_number"), d.t(f". Market's quiet, {trap_eponym(rng)} says hold.")),
          lambda: (d.t(f"Done — {rng.randint(10, 300)} shares sold at {rng.uniform(50, 900):.2f}. Settles "), d.v(*DT(rng)), d.t(".")),
          lambda: (c.mention(d, rng, ("first", "nick")), d.t(", noted. I'll update the file.")),]
    for i in range(rng.randint(5, 8)):
        sender = c if i % 2 == 0 else adv; t += dt.timedelta(minutes=rng.randint(1, 45))
        d.t("["); d.v(t.strftime("%m/%d/%Y %I:%M %p"), "date_time"); d.t("] "); sender.mention(d, rng, ("full",) if sender is adv else ("full", "first")); d.t(": "); rng.choice(cl if sender is c else ad)(); d.t("\n")
    return "client_chat", d

def gen_invoice_ocr(rng, P):
    sup, cus = rng.sample(P.company, 2); ct = who(rng, P, company_domain(sup, rng)); d = Doc(); st, pc, city, ctry = eu_addr(rng, SPLIT)
    d.t("[OCR] "); d.v(sup.upper(), "company"); d.t("\n"); d.v(st, "street_address"); d.t(" · "); d.v(pc, "postcode"); d.t(" "); d.v(city, "city"); d.t("\nVAT "); d.v(rng.choice(["DE", "NL", "FR"]) + "".join(str(rng.randint(0, 9)) for _ in range(9)), "tax_id")
    d.t(f"\n\nINVOICE {rng.randint(2026, 2027)}/{rng.randint(100, 999)}   date "); d.v(fmt_date(rand_date(rng, 2026, 2027), "dot"), "date"); d.t("\nTo: "); d.v(cus, "company"); d.t(" — attn "); who(rng, P).mention(d, rng, ("initlast", "full"))
    d.t("\n\n")
    for _ in range(rng.randint(2, 4)): d.t(f"{trap_code(rng):<28} {rng.randint(1, 20):>3} x {rng.uniform(10, 900):>8.2f}\n")
    d.t("\nPlease remit to IBAN "); put_split(d, iban(rng, rng.choice(["DE", "NL", "FR"]), grouped=True), "iban", rng, width=rng.choice([14, 19])); d.t("\nBIC "); d.v(bic(rng), "swift_bic")
    d.t("\nQueries: "); ct.mention(d, rng, ("first", "full")); d.t(", "); d.v(obfuscated_email(ct.p, ct.dom, rng), "email"); d.t(", "); d.v(intl_phone(rng), "phone_number"); d.t("\n")
    return "invoice", d

def gen_remittance(rng, P):
    a, b = who(rng, P), who(rng, P); d = Doc()
    if rng.random() < 0.5:
        d.t(":20:"); d.t(serial(rng)); d.t("\n:32A:"); d.v(rand_date(rng, 2026, 2027).strftime("%y%m%d"), "date"); d.t(f"USD{rng.randint(100, 90000)},00\n:50K:/"); d.v(acct(rng), "account_number"); d.t("\n")
        d.v(a.p.full.upper(), "name"); d.t("\n:59:/"); d.v(iban(rng, grouped=False), "iban"); d.t("\n"); d.v(b.p.full.upper(), "name"); d.t("\n:70:")
        d.t("SALARY ADVANCE FOR "); d.v(f"{b.p.first[0]}. {b.p.last}".upper(), "name"); d.t(" PER "); d.v(a.ini, "name"); d.t(f"\n:72:/BNF/TEL "); d.v(intl_phone(rng).replace(" ", ""), "phone_number"); d.t("\n")
        return "swift_mt103", d
    d.t('<CdtTrfTxInf><Amt><InstdAmt Ccy="EUR">' + f"{rng.uniform(10, 9000):.2f}" + "</InstdAmt></Amt>\n <Cdtr><Nm>"); d.v(f"{b.p.last} {b.p.first}".upper(), "name"); d.t("</Nm></Cdtr>\n <CdtrAcct><Id><IBAN>"); d.v(iban(rng, grouped=False), "iban")
    d.t("</IBAN></Id></CdtrAcct>\n <RmtInf><Ustrd>"); d.t(rng.choice(["Miete ", "Rent ", "Loyer "])); d.v(fmt_date(rand_date(rng, 2026, 2027), "dot"), "date"); d.t(" Whg 3 / "); d.v(a.p.first, "first_name"); d.t(" + "); d.v(who(rng, P).p.first, "first_name"); d.t(f" / Vertrag {trap_code(rng)}</Ustrd></RmtInf>\n")
    d.t(" <RltdRmtInf><RmtLctnDtls><ElctrncAdr>"); d.v(a.p.personal_email, "email"); d.t("</ElctrncAdr></RmtLctnDtls></RltdRmtInf>\n</CdtTrfTxInf>\n")
    return "iso20022_xml", d

def gen_tax_ocr(rng, P):
    p = who(rng, P); a = Address(rng, P); d = Doc(); w = rng.uniform(20000, 200000)
    if rng.random() < 0.5:
        d.t("W-2 Wage and Tax 2025 (photo of form, OCR)\na Employee SSN "); d.v(p.p.ssn.replace("-", " "), "ssn"); d.t("   OMB No. 1545-0029\nb EIN "); d.v(ein(rng), "tax_id")
        d.t("\nc "); d.v(rng.choice(P.company), "company"); d.t("\n"); d.v(Address(rng, P).street, "street_address"); d.t("\ne "); d.v(p.p.first, "first_name"); d.t(" "); d.v(p.p.last, "last_name"); d.t("\nf ")
        d.v(a.street, "street_address"); d.t("\n"); d.v(a.city, "city"); d.t(" "); d.v(a.state, "state"); d.t(" "); d.v(a.zip, "postcode"); d.t(f"\n1 {w:,.2f}  2 {w * .15:,.2f}  12a DD {rng.uniform(2000, 15000):,.2f}\n")
        return "tax_w2", d
    d.t("1099-NEC 2025 — copy B (scan)\nPAYER: "); d.v(rng.choice(P.company), "company"); d.t(" TIN "); d.v(ein(rng), "tax_id"); d.t("\nRECIPIENT: "); p.mention(d, rng, ("upper", "full")); d.t(" TIN ")
    v = rng.choice([p.p.ssn, ein(rng)]); d.v(v, "ssn" if v.count("-") == 2 else "tax_id")
    d.t("\n"); put_address(d, a); d.t(f"\n1 Nonemployee compensation ${money(rng, 600, 90000)}\nAcct no. "); d.v(acct(rng, 6, 9), "account_number"); d.t(f"  ({trap_code(rng)})\n")
    return "tax_1099", d

def gen_claim_narr(rng, P):
    p, w = who(rng, P), who(rng, P); d = Doc()
    d.t("Adjuster file note\nClaim CLM-" + str(rng.randint(10**6, 10**7)) + "   Policy "); d.v(f"AUT-{rng.randint(10**6, 10**8)}", "customer_id"); d.t("\n\n")
    d.t("Spoke with insured "); p.mention(d, rng, ("full",)); d.t(" ("); d.v(p.p.mobile, "phone_number"); d.t(") on "); d.v(*DT(rng)); d.t(". ")
    p.mention(d, rng, ("first", "nick")); d.t(" states the other vehicle (plate "); d.v(plate(rng), "license_plate"); d.t(") ran the light at ")
    d.t(f"{rng.choice(P.street)} and {rng.choice(P.street)}. Witness "); w.mention(d, rng, ("full",)); d.t(" left a voicemail; callback "); d.v(spaced_phone(rng), "phone_number")
    d.t(", email "); d.v(obfuscated_email(w.p, "gmail.com", rng), "email"); d.t(".\nInsured vehicle VIN "); put_split(d, vin(rng), "vehicle_identifier", rng, width=9)
    d.t(f". Body shop: "); d.v(rng.choice(P.company), "company"); d.t(f" (estimate {trap_code(rng)}). Rental through {trap_tool(rng)} until "); d.v(*DT(rng)); d.t(".\n")
    d.t("Prior claim under the same policy by "); q = who(rng, P); q.mention(d, rng, ("initlast",)); d.t(" (the insured's son) in 2024 — closed. Recommend pay; "); u = who(rng, P); u.mention(d, rng, ("init",)); d.t(f" to review. {trap_role(rng).capitalize()} cc'd.\n")
    return "insurance_claim", d

GENERATORS = [(gen_payment_email, 30), (gen_scanned_statement, 25), (gen_kyc_intl, 25), (gen_loan_notes, 25), (gen_client_chat, 20), (gen_invoice_ocr, 20),
              (gen_remittance, 20), (gen_tax_ocr, 15), (gen_claim_narr, 20)]
OCR_TYPES = {"bank_statement": 0.02, "invoice": 0.015, "tax_w2": 0.02, "tax_1099": 0.02}

def build(seed=SEED, prefix="dev_finance_hard"):
    rng = random.Random(seed); P = Pools(SPLIT); rows = []
    plan = [g for g, n in GENERATORS for _ in range(n)]; rng.shuffle(plan)
    for i, g in enumerate(plan):
        doc_type, d = g(rng, P); text, spans = d.build()
        if doc_type in OCR_TYPES and rng.random() < 0.7: text = ocr_noise(text, rng, OCR_TYPES[doc_type])
        rows.append({"id": f"{prefix}_{i:04d}", "source": "synthetic_finance_hard", "domain": "finance",
                     "fmt": "unstructured" if doc_type in ("payment_message", "loan_application", "client_chat", "insurance_claim") else "structured",
                     "doc_type": doc_type, "text": text, "spans": spans})
    return rows

if __name__ == "__main__":
    out = os.path.join(ROOT, "data", "eval", "dev_finance_hard.jsonl"); rows = build()
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} docs -> {os.path.relpath(out, ROOT)}")
