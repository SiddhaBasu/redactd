"""FINANCE pack v2 (HARD), HELD-OUT split. Lives ONLY on claude/research-heldout. Never merge, never tune on it.

    python data/tools/heldout/gen_finance_hard_ho.py  -> data/eval/heldout_finance_hard.jsonl (200 docs, seed 3316580)

Separate generator from data/tools/gen_finance_hard.py (different templates: finance-team chat about paying people,
PDF-to-text UK statements with wrapped descriptions, emailed KYC, mortgage-broker call transcripts, card-support live
chat, freelancer invoices in email text, MT103 terminal printouts, pain.008 direct-debit mandates, 1099-K / W-2c
scans, FNOL call transcripts) and the other half of every value pool. Same helpers and gold policy.
"""
from __future__ import annotations
import datetime as dt, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from synth_common import *  # noqa: F401,F403
from synth_common import ROOT
from synth_hard import *  # noqa: F401,F403

SEED = 3316580; SPLIT = "heldout"
BANKS = ["Thamesbridge Building Society", "Northfold Bank plc", "Eastwick Federal Savings", "Pinewater Community Bank", "Lakemont Trust Company"]

def who(rng, P, dom=None): return Ident(Person(rng, P, dom), rng, dom)
def DT(rng, style=None):
    x = rand_date(rng, 2026, 2027); return (fmt_date(x, style) if style else any_date(rng, x), "date")

def gen_fin_chat(rng, P):
    ppl = [who(rng, P) for _ in range(3)]; d = Doc(); t = dt.datetime.combine(rand_date(rng, 2026, 2027), dt.time(rng.randint(8, 12), rng.randint(0, 59)))
    d.t("finance-ops (Teams)\n")
    for _ in range(rng.randint(6, 10)):
        s = rng.choice(ppl); o = who(rng, P); t += dt.timedelta(minutes=rng.randint(1, 30))
        d.t("["); d.v(t.strftime("%H:%M"), "time"); d.t("] "); s.mention(d, rng, ("first", "full")); d.t(": ")
        rng.choice([lambda: (d.t("new starter "), o.mention(d, rng, ("full",)), d.t(" not on payroll yet — sort code "), d.v(sort_code(rng), "bank_routing_number"), d.t(" acc "), d.v(str(rng.randint(10**7, 10**8 - 1)), "account_number")),
                    lambda: (d.t("refund for "), o.mention(d, rng, ("initlast",)), d.t(" bounced, IBAN was\n"), put_split(d, iban(rng, rng.choice(["GB", "IE", "NL"]), grouped=True), "iban", rng)),
                    lambda: (d.t("who approved "), d.t(trap_code(rng)), d.t("? "), rng.choice(ppl).mention(d, rng, ("init",)), d.t("?")),
                    lambda: (d.t("pls don't paste card numbers here (looking at you "), rng.choice(ppl).mention(d, rng, ("nick",)), d.t(f") — use {trap_tool(rng)}")),
                    lambda: (d.t("supplier "), d.v(rng.choice(P.company), "company"), d.t(" changed bank, call-back done to "), d.v(intl_phone(rng), "phone_number")),
                    lambda: (d.t("NI number for the P45: "), d.v(nino(rng), "national_id")),
                    lambda: (d.t("ok"),)])()
        d.t("\n")
    return "payment_message", d

def gen_uk_pdf_statement(rng, P):
    p = who(rng, P); d = Doc(); cty = rng.choice(P.uk_city)
    d.v(rng.choice(BANKS[:2]), "company"); d.t("   Statement no. " + str(rng.randint(10, 99)) + "\n"); p.mention(d, rng, ("upper", "full")); d.t("\n"); d.v(f"{rng.randint(1, 120)} {rng.choice(P.street)}", "street_address"); d.t("\n")
    d.v(cty[0], "city"); d.t(" "); d.v(cty[1], "postcode"); d.t("\nSort code "); d.v(sort_code(rng), "bank_routing_number"); d.t("  Account "); d.v(str(rng.randint(10**7, 10**8 - 1)), "account_number"); d.t("\n\n")
    x = rand_date(rng, 2026, 2027)
    for _ in range(rng.randint(6, 10)):
        x += dt.timedelta(days=rng.randint(0, 3)); q = who(rng, P)
        d.v(f"{x.day} {MONTHS[x.month - 1][:3]}", "date"); d.t("  ")
        k = rng.randint(0, 3)
        if k == 0: d.t("Faster Payment to "); q.mention(d, rng, ("upper",)); d.t("\n        Ref: "); d.v(q.p.first.upper(), "first_name"); d.t(" RENT " + MONTHS[x.month - 1][:3].upper())
        elif k == 1: d.t("Direct Debit "); d.v(rng.choice(P.company).upper(), "company"); d.t("\n        Mandate " + trap_code(rng))
        elif k == 2: d.t(f"Card payment {rng.choice(['TESCO STORES', 'TFL TRAVEL CH', 'AMAZON.CO.UK', 'PRET A MANGER'])}\n        "); d.v(cty[0].upper(), "city")
        else: d.t("Transfer from "); q.mention(d, rng, ("initlast",)); d.t("\n        Sender sort code "); d.v(sort_code(rng), "bank_routing_number")
        d.t(f"   {rng.uniform(3, 1500):,.2f}\n")
    return "bank_statement", d

def gen_kyc_email(rng, P):
    p, rm = who(rng, P), who(rng, P); d = Doc(); st, pc, city, ctry = eu_addr(rng, SPLIT)
    d.t("Subject: docs for account opening\n\nDear "); rm.mention(d, rng, ("full", "initlast")); d.t(",\n\nAs requested: my passport no. is "); d.v(passport(rng), "passport_number"); d.t(" (issued "); d.v(*DT(rng, "dmy"))
    d.t("), date of birth "); d.v(fmt_date(p.p.dob, rng.choice(["dmy", "eu"])), "date_of_birth"); d.t(". I live at "); d.v(st, "street_address"); d.t(", "); d.v(pc, "postcode"); d.t(" "); d.v(city, "city"); d.t(" ("); d.v(ctry, "country")
    d.t("). My tax number there is "); d.v(de_taxid(rng), "tax_id"); d.t(" and my US SSN (I'm a dual citizen) is "); put_split(d, p.p.ssn, "ssn", rng, width=7)
    d.t(".\n\nMy employer is "); d.v(rng.choice(P.company), "company"); d.t("; my accountant "); a = who(rng, P); a.mention(d, rng, ("full",)); d.t(" ("); d.v(obfuscated_email(a.p, "proton.me", rng), "email"); d.t(") can confirm source of funds.\n\nBest,\n")
    p.mention(d, rng, ("first", "nick")); d.t("\n"); d.v(intl_phone(rng), "phone_number"); d.t(f"\n\n[internal] KYC ok per {trap_role(rng)}, ref {trap_code(rng)} — "); rm.mention(d, rng, ("init",)); d.t("\n")
    return "kyc_form", d

def gen_broker_call(rng, P):
    b, br = who(rng, P), who(rng, P); d = Doc()
    d.t("Call transcript (auto) — mortgage enquiry\n")
    turns = [lambda: (d.t("Hi, is that "), b.mention(d, rng, ("first",)), d.t("? It's "), br.mention(d, rng, ("first",)), d.t(" from the brokerage.")),
             lambda: (d.t("Yes. Can I give you my details? Social is "), d.v(" ".join(b.p.ssn.replace("-", "")), "ssn"), d.t(".")),
             lambda: (d.t("And the property is "), d.v(Address(rng, P).street, "street_address"), d.t(" in "), d.v(rng.choice(P.city)[0], "city"), d.t(".")),
             lambda: (d.t("My partner "), d.v(who(rng, P).nick, "first_name"), d.t(" will be on the loan too, born "), d.v(fmt_date(rand_date(rng, 1960, 2000), "long"), "date_of_birth"), d.t(".")),
             lambda: (d.t("Income is from "), d.v(rng.choice(P.company), "company"), d.t(", I'm a "), d.v(rng.choice(TITLES), "occupation"), d.t(".")),
             lambda: (d.t(f"Rates today are about {rng.uniform(5.5, 7.5):.2f} percent, {trap_eponym(rng)} aside.")),
             lambda: (d.t("Best number is "), d.v(spaced_phone(rng), "phone_number"), d.t(", or email "), d.v(obfuscated_email(b.p, "gmail.com", rng), "email"), d.t("."))]
    for i in range(rng.randint(5, 8)):
        s = br if i % 2 == 0 else b; d.t(f"[{i // 2:02d}:{rng.randint(0, 59):02d}] "); d.t("Agent" if s is br else "Caller"); d.t(" ("); s.mention(d, rng, ("full", "init")); d.t("): "); rng.choice(turns)(); d.t("\n")
    return "loan_application", d

def gen_card_support(rng, P):
    c, ag = who(rng, P), who(rng, P); d = Doc(); t = dt.datetime.combine(rand_date(rng, 2026, 2027), dt.time(rng.randint(8, 20), rng.randint(0, 59)))
    d.t("Live chat — card services\n"); cn = card(rng, True); cut = rng.randint(5, len(cn) - 4)
    msgs = [("C", lambda: (d.t("my card was declined at "), d.t(rng.choice(["Apple Pay", "a Visa terminal", "Amazon"])))),
            ("A", lambda: (d.t("Sorry about that. Can you confirm your full name and postcode?"),)),
            ("C", lambda: (c.mention(d, rng, ("full",)), d.t(", "), d.v(rng.choice(P.city)[2], "postcode"))),
            ("C", lambda: (d.t("card is "), d.v(cn[:cut].rstrip(), "credit_debit_card"), d.t(" ... sorry hit enter")),),
            ("C", lambda: (d.v(cn[cut:].lstrip(), "credit_debit_card"), d.t(" and cvv "), d.v(str(rng.randint(100, 999)), "cvv"))),
            ("A", lambda: (d.t("Please never share your CVV in chat. I've blocked it; ref "), d.t(trap_code(rng)))),
            ("A", lambda: (d.t("A new card goes to "), d.v(Address(rng, P).street, "street_address"), d.t("; I'm "), ag.mention(d, rng, ("first",)), d.t(" if you need me."))),
            ("C", lambda: (d.t("thanks "), ag.mention(d, rng, ("first", "nick"))))]
    for who_, f in msgs:
        if rng.random() < 0.2: continue
        t += dt.timedelta(seconds=rng.randint(10, 120)); d.v(t.strftime("%I:%M %p").lstrip("0"), "time"); d.t(" ")
        if who_ == "C": c.mention(d, rng, ("first",))
        else: d.t("Agent "); ag.mention(d, rng, ("first", "init"))
        d.t(": "); f(); d.t("\n")
    return "client_chat", d

def gen_freelance_invoice(rng, P):
    f, cl = who(rng, P), who(rng, P); d = Doc(); cty = rng.choice(P.uk_city)
    d.t("Hi "); cl.mention(d, rng, ("first", "nick")); d.t(",\n\nInvoice #"); d.t(str(rng.randint(30, 99))); d.t(f" for {rng.choice(['October', 'November', 'December'])} below.\n\n"); f.mention(d, rng, ("full",)); d.t("\n")
    d.v(f"{rng.randint(1, 99)} {rng.choice(P.street)}", "street_address"); d.t(", "); d.v(cty[0], "city"); d.t(" "); d.v(cty[1], "postcode"); d.t("\nUTR: "); d.v(f"{rng.randint(10000, 99999)} {rng.randint(10000, 99999)}", "tax_id")
    d.t(f"\n\nDesign work, {rng.randint(10, 60)} hrs @ £{rng.randint(30, 90)}  = £{rng.randint(800, 5000):,}\n\nPay to: sort code "); d.v(sort_code(rng), "bank_routing_number"); d.t(", acc "); d.v(str(rng.randint(10**7, 10**8 - 1)), "account_number")
    d.t(" or PayPal "); d.v(f.p.personal_email, "email"); d.t(f"\nDue in 30 days. Billed to "); d.v(rng.choice(P.company), "company"); d.t(f" PO {trap_code(rng)}.\n\nThanks!\n"); f.mention(d, rng, ("first", "init")); d.t("\n")
    return "invoice", d

def gen_mt103_print(rng, P):
    a, b = who(rng, P), who(rng, P); d = Doc()
    d.t("----- SWIFT MESSAGE PRINTOUT -----\nMessage Type   : 103\nSender BIC     : "); d.v(bic(rng), "swift_bic"); d.t("\nReceiver BIC   : "); d.v(bic(rng), "swift_bic")
    d.t("\nTransaction Ref: " + serial(rng) + "\nValue Date     : "); d.v(fmt_date(rand_date(rng, 2026, 2027), "iso"), "date"); d.t(f"\nAmount         : GBP {rng.uniform(100, 99000):,.2f}\nOrdering Cust. : ")
    d.v(a.p.full, "name"); d.t("\n                 A/C "); d.v(iban(rng, "GB", grouped=True), "iban"); d.t("\n                 "); d.v(f"{rng.randint(1, 99)} {rng.choice(P.street)}", "street_address")
    d.t("\nBeneficiary    : "); d.v(b.p.full, "name"); d.t("\n                 A/C "); put_split(d, iban(rng, rng.choice(["DE", "FR", "NL"]), grouped=True), "iban", rng)
    d.t("\nRemittance     : "); d.t(rng.choice(["GIFT FOR ", "LOAN REPAY ", "SCHOOL FEES "])); d.v(b.p.first.upper(), "first_name"); d.t(" FROM "); d.v(a.ini, "name"); d.t("\nCharges        : SHA\n----------------------------------\n")
    return "swift_mt103", d

def gen_pain008(rng, P):
    cr = rng.choice(P.company); d = Doc()
    d.t('<Document xmlns="urn:iso:std:iso:20022:tech:xsd:pain.008.001.08"><CstmrDrctDbtInitn>\n <GrpHdr><MsgId>DD' + str(rng.randint(10**8, 10**9)) + "</MsgId><CreDtTm>"); d.v(f"{fmt_date(rand_date(rng, 2026, 2027), 'iso')}T09:00:00", "date_time")
    d.t("</CreDtTm><InitgPty><Nm>"); d.v(cr, "company"); d.t("</Nm></InitgPty></GrpHdr>\n")
    for _ in range(rng.randint(2, 4)):
        p = who(rng, P)
        d.t(f" <DrctDbtTxInf><InstdAmt Ccy=\"EUR\">{rng.uniform(5, 400):.2f}</InstdAmt><DrctDbtTx><MndtRltdInf><MndtId>MNDT-{rng.randint(10**5, 10**6)}</MndtId><DtOfSgntr>"); d.v(fmt_date(rand_date(rng, 2020, 2026), "iso"), "date")
        d.t("</DtOfSgntr></MndtRltdInf></DrctDbtTx>\n  <Dbtr><Nm>"); p.mention(d, rng, ("full", "upper", "lastfirst")); d.t("</Nm></Dbtr><DbtrAcct><Id><IBAN>"); d.v(iban(rng, rng.choice(["DE", "FR", "ES", "NL"])), "iban")
        d.t("</IBAN></Id></DbtrAcct><RmtInf><Ustrd>Member "); d.v(f"M{rng.randint(10**5, 10**6)}", "customer_id"); d.t(" "); d.v(p.p.first, "first_name"); d.t(f" {trap_code(rng)}</Ustrd></RmtInf></DrctDbtTxInf>\n")
    d.t("</CstmrDrctDbtInitn></Document>\n")
    return "iso20022_xml", d

def gen_tax_scan2(rng, P):
    p = who(rng, P); a = Address(rng, P); d = Doc()
    if rng.random() < 0.5:
        d.t("Form W-2c Corrected Wage and Tax Statement (scan)\nEmployer: "); d.v(rng.choice(P.company), "company"); d.t("  EIN "); d.v(ein(rng), "tax_id"); d.t("\nEmployee's correct SSN: "); d.v(p.p.ssn, "ssn")
        d.t("\nPreviously reported name: "); d.v(f"{p.p.first} {typo(p.p.last, rng)}", "name"); d.t("\nCorrect name: "); p.mention(d, rng, ("full",)); d.t("\nAddress: "); put_address(d, a)
        d.t(f"\nBox 1 previously {rng.uniform(20000, 150000):,.2f} correct {rng.uniform(20000, 150000):,.2f}\n")
        return "tax_w2", d
    d.t("1099-K Payment Card and Third Party Network Transactions 2025 (scan)\nFILER: "); d.v(rng.choice(["Lattice Pay Ltd", "Quayline Merchant Services", rng.choice(P.company)]), "company"); d.t("  TIN "); d.v(ein(rng), "tax_id")
    d.t("\nPAYEE: "); p.mention(d, rng, ("upper", "full")); d.t("  TIN "); d.v(f"XXX-XX-{p.p.ssn[-4:]}", "ssn"); d.t("\n"); put_address(d, a); d.t("\nAccount number: "); d.v(f"{p.p.handle}-{rng.randint(1000, 9999)}", "account_number")
    d.t(f"\n1a Gross amount {rng.uniform(600, 80000):,.2f}  3 Number of transactions {rng.randint(20, 900)}  MCC {rng.randint(1000, 9999)}\n")
    return "tax_1099", d

def gen_fnol(rng, P):
    c, ag = who(rng, P), who(rng, P); d = Doc()
    d.t("FNOL call notes — "); d.v(rng.choice(["Harrier Life & General", "Brackenridge Assurance", rng.choice(P.company)]), "company"); d.t("\n")
    d.t("Caller: "); c.mention(d, rng, ("full",)); d.t(", policy "); d.v(f"HM{rng.randint(10**6, 10**7)}", "customer_id"); d.t(", cb "); d.v(spaced_phone(rng), "phone_number"); d.t("\n")
    d.t("Loss: "); d.t(rng.choice(["kitchen fire", "burst pipe", "storm damage to roof", "theft from garage"])); d.t(" on "); d.v(*DT(rng)); d.t(" approx "); d.v(rand_time(rng), "time"); d.t(" at "); put_address(d, Address(rng, P))
    d.t(".\nNeighbour "); n = who(rng, P); n.mention(d, rng, ("first",)); d.t(" (surname unknown) called 911. "); c.mention(d, rng, ("first", "nick")); d.t("'s landlord is "); d.v(rng.choice(P.company), "company"); d.t(", contact ")
    l = who(rng, P); l.mention(d, rng, ("initlast",)); d.t(" "); d.v(obfuscated_email(l.p, "outlook.com", rng), "email"); d.t(f".\nVendor dispatched via {trap_tool(rng)} ({trap_code(rng)}). Handler: "); ag.mention(d, rng, ("init",)); d.t(f"; escalate to {trap_role(rng)} if > $25k.\n")
    return "insurance_claim", d

GENERATORS = [(gen_fin_chat, 30), (gen_uk_pdf_statement, 25), (gen_kyc_email, 25), (gen_broker_call, 25), (gen_card_support, 20), (gen_freelance_invoice, 20),
              (gen_mt103_print, 10), (gen_pain008, 10), (gen_tax_scan2, 15), (gen_fnol, 20)]
OCR_TYPES = {"bank_statement": 0.02, "tax_w2": 0.02, "tax_1099": 0.02}

def build(seed=SEED):
    rng = random.Random(seed); P = Pools(SPLIT); rows = []
    plan = [g for g, n in GENERATORS for _ in range(n)]; rng.shuffle(plan)
    for i, g in enumerate(plan):
        doc_type, d = g(rng, P); text, spans = d.build()
        if doc_type in OCR_TYPES and rng.random() < 0.7: text = ocr_noise(text, rng, OCR_TYPES[doc_type])
        rows.append({"id": f"heldout_finance_hard_{i:04d}", "source": "synthetic_finance_hard_heldout", "domain": "finance",
                     "fmt": "unstructured" if doc_type in ("payment_message", "loan_application", "client_chat", "insurance_claim", "kyc_form", "invoice") else "structured",
                     "doc_type": doc_type, "text": text, "spans": spans})
    return rows

if __name__ == "__main__":
    out = os.path.join(ROOT, "data", "eval", "heldout_finance_hard.jsonl"); rows = build()
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} docs -> {os.path.relpath(out, ROOT)}")
