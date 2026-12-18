"""FINANCE pack v2, HELD-OUT split. Lives ONLY on claude/research-heldout. Never merge, never tune on it.

    python data/tools/heldout/gen_finance_ho.py   -> data/eval/heldout_finance_v2.jsonl (200 docs, seed 5582913)

Separate generator from data/tools/gen_finance.py: different templates (UK current-account statements with sort
codes, JSON loan payloads, corporate KYC with beneficial owners, EU VAT invoices, MT103 with structured :50F:/:59F:,
camt.053 statements, NACHA WEB/CCD with addenda, ACATS transfer forms, FIX execution reports, W-2 payroll extracts,
1099-B / 1099-R, life-insurance beneficiary forms, residential leases and guaranties, chargeback / wire / AML CSVs)
and the other half of every value pool in synth_common. Same gold policy as dev (research/data/DATASHEET.md).
"""
from __future__ import annotations
import datetime as dt, json, os, random, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from synth_common import *  # noqa: F401,F403
from synth_common import ROOT

SEED = 5582913
BANKS = ["Thamesbridge Building Society", "Northfold Bank plc", "Saltire Mutual", "Eastwick Federal Savings", "Pinewater Community Bank",
         "Lakemont Trust Company", "Ravenmoor Bank", "Silverstrand Credit Union"]  # fictional
FIRMS = ["Ashgrove Securities LLC", "Fenwick Lane Investments", "Quarrystone Brokerage"]
INSURERS = ["Lindqvist Hollow Life", "Brackenridge Assurance", "Cedarpoint Mutual Life"]

def N(p): return (p.full, "name")
def iso_ts(rng): return f"{fmt_date(rand_date(rng, 2026, 2027), 'iso')}T{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}"

def gen_uk_statement(rng, P):
    p = Person(rng, P); d = Doc(); bank = rng.choice(BANKS[:3]); city, pc = rng.choice(P.uk_city)
    d.t("Your current account statement\n"); d.v(bank, "company"); d.t("\n\n"); d.v(p.full, "name"); d.t("\n")
    d.v(f"Flat {rng.randint(1, 30)}, {rng.randint(1, 200)} {rng.choice(P.street)}", "street_address"); d.t("\n"); d.v(city, "city"); d.t("\n"); d.v(pc, "postcode"); d.t("\n\n")
    d.t("Sort code "); d.v(f"{rng.randint(10, 99)}-{rng.randint(10, 99)}-{rng.randint(10, 99)}", "bank_routing_number"); d.t("   Account number "); d.v(str(rng.randint(10**7, 10**8 - 1)), "account_number")
    d.t("\nIBAN "); d.v(iban(rng, "GB", grouped=True), "iban"); d.t("   BIC "); d.v(bic(rng, "GB"), "swift_bic"); d.t("\n\n")
    x = rand_date(rng, 2026, 2027); bal = rng.uniform(100, 8000)
    d.t("Date        Payment type and details                     Paid out   Paid in    Balance\n")
    for _ in range(rng.randint(6, 11)):
        x += dt.timedelta(days=rng.randint(0, 3)); kind = rng.randint(0, 4); q = Person(rng, P)
        d.v(f"{x.day:02d} {MONTHS[x.month - 1][:3]} {str(x.year)[2:]}", "date"); d.t("   ")
        if kind == 0: d.t("FPI "); d.v(q.full.upper(), "name"); d.t(" RENT SHARE"); amt = rng.uniform(100, 900)
        elif kind == 1: d.t("DD "); d.v(rng.choice(P.company).upper(), "company"); d.t(f" REF {rng.randint(10**6, 10**7)}"); amt = -rng.uniform(10, 400)
        elif kind == 2: d.t("BGC "); d.v(rng.choice(P.company).upper(), "company"); d.t(" SALARY"); amt = rng.uniform(1800, 5200)
        elif kind == 3: d.t(f"CPT {rng.choice(['LNK', 'CASH'])} "); d.v(city.upper(), "city"); amt = -rng.choice([20, 50, 100])
        else: d.t("FPO "); d.v(q.full.upper(), "name"); d.t(f" {rng.choice(['BIRTHDAY', 'DINNER', 'LOAN BACK'])}"); amt = -rng.uniform(5, 300)
        bal += amt; d.t(f"   {'' if amt > 0 else f'{-amt:,.2f}':>9}  {f'{amt:,.2f}' if amt > 0 else '':>9}  {bal:,.2f}\n")
    d.t("\nArranged overdraft limit £500. FSCS protected up to £85,000.\n")
    return "bank_statement", d

def gen_loan_json(rng, P):
    p = Person(rng, P); a = Address(rng, P); d = Doc(); co = Person(rng, P)
    d.t('{\n  "application_id": "APP-' + str(rng.randint(10**7, 10**8)) + '",\n  "product": "' + rng.choice(["AUTO_REFI", "HELOC", "PERSONAL_UNSECURED"]) + '",\n  "submitted_at": "')
    d.v(iso_ts(rng) + "Z", "date_time"); d.t('",\n  "applicant": {\n    "first_name": "'); d.v(p.first, "first_name"); d.t('",\n    "last_name": "'); d.v(p.last, "last_name")
    d.t('",\n    "dob": "'); d.v(p.dob.isoformat(), "date_of_birth"); d.t('",\n    "ssn": "'); d.v(p.ssn.replace("-", "") if rng.random() < 0.5 else p.ssn, "ssn")
    d.t('",\n    "email": "'); d.v(p.personal_email, "email"); d.t('",\n    "phone": "'); d.v(p.mobile, "phone_number"); d.t('",\n    "address": {"line1": "'); d.v(a.street, "street_address")
    d.t('", "city": "'); d.v(a.city, "city"); d.t('", "state": "'); d.v(a.state, "state"); d.t('", "zip": "'); d.v(a.zip, "postcode"); d.t('"},\n')
    d.t('    "employment": {"employer": "'); d.v(rng.choice(P.company), "company"); d.t('", "title": "'); d.v(rng.choice(TITLES), "occupation"); d.t('", "status": "')
    d.v(rng.choice(["employed_full_time", "self_employed", "retired"]), "employment_status"); d.t(f'", "annual_income": {rng.randint(30, 300) * 1000}}},\n')
    d.t('    "id_document": {"type": "drivers_license", "number": "'); d.v(dl_number(rng), "driver_license_number"); d.t('", "state": "'); d.v(a.state, "state"); d.t('"}\n  },\n')
    if rng.random() < 0.5:
        d.t('  "collateral": {"vin": "'); d.v(vin(rng), "vehicle_identifier"); d.t(f'", "year": {rng.randint(2015, 2026)}, "mileage": {rng.randint(5, 140) * 1000}}},\n')
    if rng.random() < 0.5:
        d.t('  "co_applicant": {"name": "'); d.v(co.full, "name"); d.t('", "dob": "'); d.v(co.dob.isoformat(), "date_of_birth"); d.t('"},\n')
    d.t('  "disbursement": {"routing": "'); d.v(aba(rng), "bank_routing_number"); d.t('", "account": "'); d.v(acct(rng), "account_number"); d.t('"},\n')
    d.t(f'  "requested_amount": {rng.randint(5, 150) * 1000}, "term_months": {rng.choice([36, 48, 60, 120])}, "credit_score_band": "{rng.choice(["A", "B", "C"])}",\n  "client_ip": "')
    d.v(ipv4(rng), "ipv4"); d.t('"\n}\n')
    return "loan_application", d

def gen_corp_kyc(rng, P):
    co = rng.choice(P.company); d = Doc(); a = Address(rng, P)
    d.t("CORPORATE ACCOUNT ONBOARDING — Customer Due Diligence\n\nLegal entity name: "); d.v(co + " LLC", "company"); d.t("\nRegistered address: "); put_address(d, a)
    d.t("\nEIN: "); d.v(ein(rng), "tax_id"); d.t(f"\nEntity type: LLC   Formation state: Delaware   NAICS: {rng.randint(100000, 999999)}\n\nBeneficial owners (25% or more) and control person\n")
    d.t("Name | DOB | Ownership | ID | Residential address\n")
    for i in range(rng.randint(1, 3)):
        p = Person(rng, P); pa = Address(rng, P)
        d.v(p.full, "name"); d.t(" | "); d.v(fmt_date(p.dob, "us"), "date_of_birth"); d.t(f" | {rng.choice([25, 30, 40, 50, 100])}% | ")
        if rng.random() < 0.6: d.t("SSN "); d.v(p.ssn, "ssn")
        else: d.t("Passport "); d.v(passport(rng), "passport_number"); d.t(" ("); d.v(rng.choice(["Canada", "Germany", "Brazil", "Japan"]), "country"); d.t(")")
        d.t(" | "); put_address(d, pa); d.t("\n")
    cp = Person(rng, P, company_domain(co, rng))
    d.t("\nAuthorised signer: "); d.v(cp.full, "name"); d.t(", "); d.v(rng.choice(["Managing Member", "CFO", "Controller"]), "occupation"); d.t(", "); d.v(cp.work_email, "email"); d.t(", "); d.v(cp.phone, "phone_number")
    d.t("\nRisk score: 34 (medium)   Screening ref: SCR-" + str(rng.randint(10**5, 10**6)) + "   Reviewed: "); d.v(fmt_date(rand_date(rng, 2026, 2027), "iso"), "date"); d.t("\n")
    return "kyc_form", d

def gen_vat_invoice(rng, P):
    sup, cus = rng.sample(P.company, 2); d = Doc(); cc = rng.choice(["DE", "FR", "NL", "IE"]); c = Person(rng, P, company_domain(sup, rng))
    d.t("RECHNUNG / INVOICE\n"); d.v(sup, "company"); d.t(f" {rng.choice(['GmbH', 'SAS', 'B.V.', 'Ltd'])}\n"); d.v(f"{rng.choice(P.street)} {rng.randint(1, 120)}", "street_address"); d.t("\n")
    d.t("VAT ID: "); d.v(cc + "".join(str(rng.randint(0, 9)) for _ in range(9)), "tax_id"); d.t("\n\nInvoice no.: " + f"{rng.randint(2026, 2027)}-{rng.randint(1000, 9999)}" + "   Date: ")
    d.v(fmt_date(rand_date(rng, 2026, 2027), "dot"), "date"); d.t("   Delivery date: "); d.v(fmt_date(rand_date(rng, 2026, 2027), "dot"), "date"); d.t("\nCustomer: "); d.v(cus, "company"); d.t(", attn. ")
    b = Person(rng, P); d.v(b.full, "name"); d.t("\nCustomer VAT ID: "); d.v(rng.choice(["DE", "FR", "NL"]) + "".join(str(rng.randint(0, 9)) for _ in range(9)), "tax_id"); d.t("\n\n")
    net = 0
    for _ in range(rng.randint(2, 4)):
        u = rng.uniform(40, 3000); q = rng.randint(1, 12); net += u * q; d.t(f"{q:>3} x {rng.choice(['Wartung', 'Lizenz', 'Beratung', 'Hosting'])} @ EUR {u:,.2f}\n")
    d.t(f"Net EUR {net:,.2f}  VAT 19% EUR {net * .19:,.2f}  Gross EUR {net * 1.19:,.2f}\n\nPayable within 14 days to IBAN "); d.v(iban(rng, cc if cc != "IE" else "IE"), "iban"); d.t(" BIC "); d.v(bic(rng, cc), "swift_bic")
    d.t("\nContact: "); d.v(c.full, "name"); d.t(" · "); d.v(c.work_email, "email"); d.t(" · "); d.v(f"+{rng.choice([49, 33, 31, 353])} {rng.randint(10, 99)} {rng.randint(1000000, 9999999)}", "phone_number"); d.t("\n")
    return "invoice", d

def gen_mt103_f(rng, P):
    a, b = Person(rng, P), Person(rng, P); aa, ba = Address(rng, P), Address(rng, P); d = Doc(); sb, rb = bic(rng), bic(rng)
    d.t("Message type: MT103 Single Customer Credit Transfer\nSender: "); d.v(sb, "swift_bic"); d.t("\nReceiver: "); d.v(rb, "swift_bic"); d.t("\n")
    d.t(f":20:{serial(rng)}\n:23B:CRED\n:32A:"); vd = rand_date(rng, 2026, 2027); d.v(vd.strftime("%y%m%d"), "date"); d.t(f"EUR{rng.randint(500, 400000)},{rng.randint(0, 99):02d}\n")
    d.t(f":33B:EUR{rng.randint(500, 400000)},00\n:50F:/"); d.v(iban(rng, grouped=False), "iban"); d.t("\n1/"); d.v(a.full.upper(), "name"); d.t("\n2/"); d.v(aa.street.upper(), "street_address")
    d.t("\n3/US/"); d.v(aa.city.upper(), "city"); d.t("\n4/"); d.v(a.dob.strftime("%Y%m%d"), "date_of_birth"); d.t("\n:59F:/"); d.v(iban(rng, grouped=False), "iban"); d.t("\n1/")
    d.v(b.full.upper(), "name"); d.t("\n2/"); d.v(ba.street.upper(), "street_address"); d.t("\n3/US/"); d.v(ba.city.upper(), "city")
    d.t(f"\n:70:/RFB/{rng.randint(10**5, 10**6)} SCHOOL FEES\n:71A:SHA\n:72:/INS/"); d.v(bic(rng), "swift_bic"); d.t("\n")
    return "swift_mt103", d

def gen_camt053(rng, P):
    p = Person(rng, P); d = Doc()
    d.t('<Document xmlns="urn:iso:std:iso:20022:tech:xsd:camt.053.001.08">\n <BkToCstmrStmt>\n  <GrpHdr><MsgId>STMT' + str(rng.randint(10**8, 10**9)) + "</MsgId><CreDtTm>"); d.v(iso_ts(rng), "date_time"); d.t("</CreDtTm></GrpHdr>\n  <Stmt>\n   <Acct><Id><IBAN>")
    d.v(iban(rng, grouped=False), "iban"); d.t("</IBAN></Id><Ownr><Nm>"); d.v(p.full, "name"); d.t("</Nm></Ownr><Svcr><FinInstnId><BICFI>"); d.v(bic(rng), "swift_bic"); d.t("</BICFI></FinInstnId></Svcr></Acct>\n")
    for _ in range(rng.randint(2, 4)):
        q = Person(rng, P); cr = rng.random() < 0.5
        d.t(f'   <Ntry><Amt Ccy="EUR">{rng.uniform(10, 9000):.2f}</Amt><CdtDbtInd>{"CRDT" if cr else "DBIT"}</CdtDbtInd><BookgDt><Dt>'); d.v(fmt_date(rand_date(rng, 2026, 2027), "iso"), "date"); d.t("</Dt></BookgDt>\n")
        d.t(f"    <NtryDtls><TxDtls><Refs><AcctSvcrRef>{serial(rng)}</AcctSvcrRef></Refs><RltdPties><{'Dbtr' if cr else 'Cdtr'}><Pty><Nm>")
        if rng.random() < 0.6: d.v(q.full, "name")
        else: d.v(rng.choice(P.company), "company")
        d.t(f"</Nm></Pty></{'Dbtr' if cr else 'Cdtr'}><{'DbtrAcct' if cr else 'CdtrAcct'}><Id><IBAN>"); d.v(iban(rng, grouped=False), "iban"); d.t(f"</IBAN></Id></{'DbtrAcct' if cr else 'CdtrAcct'}></RltdPties></TxDtls></NtryDtls></Ntry>\n")
    d.t("  </Stmt>\n </BkToCstmrStmt>\n</Document>\n")
    return "iso20022_xml", d

def gen_nacha_web(rng, P):
    co = rng.choice(P.company); d = Doc(); odfi = aba(rng)
    def fld(val, w, label): d.v(val, label); d.t(" " * (w - len(val)))
    d.t("1 0"); d.v(odfi, "bank_routing_number"); d.t(f" {rng.randint(10**8, 10**9 - 1)}{rand_date(rng, 2026, 2027).strftime('%y%m%d')}0830B094101{'ODFI':<23}"); fld(co.upper()[:23].strip(), 23, "company"); d.t(" " * 8 + "\n")
    sec = rng.choice(["WEB", "CCD"]); d.t("5225"); fld(co.upper()[:16].strip(), 16, "company"); d.t(f"{'SUBSCRIPTION':<20}1"); d.v(ein(rng).replace("-", ""), "tax_id"); d.t(f"{sec}{'MONTHLY':<10}{'':6}")
    eff = rand_date(rng, 2026, 2027); d.v(eff.strftime("%y%m%d"), "date"); d.t("   1" + odfi[:8] + "0000001\n")
    for i in range(rng.randint(2, 5)):
        p = Person(rng, P); acc = acct(rng, 7, 15)
        d.t("627"); d.v(aba(rng), "bank_routing_number"); fld(acc, 17, "account_number"); d.t(f"{rng.randint(999, 99999):010d}")
        fld(f"{rng.choice(['CUS', 'SUB'])}{rng.randint(10**6, 10**7)}", 15, "customer_id"); fld(p.full.upper()[:22].strip(), 22, "name"); d.t(f"S1{odfi[:8]}{i + 1:07d}\n")
        d.t("705" + f"{'WEB AUTH IP ':<12}"); d.v(ipv4(rng), "ipv4"); d.t(" " * 50 + f"0001{i + 1:07d}\n")
    d.t("822500000" + "0" * 20 + " " * 49 + odfi[:8] + "0000001\n")
    return "nacha_ach", d

def gen_acats(rng, P):
    p = Person(rng, P); a = Address(rng, P); d = Doc(); j = Person(rng, P)
    d.t("ACCOUNT TRANSFER FORM (ACATS)\nReceiving firm: "); d.v(rng.choice(FIRMS), "company"); d.t("\n\n1. Account owner\nName: "); d.v(p.full, "name")
    if rng.random() < 0.4: d.t("   Joint owner: "); d.v(j.full, "name")
    d.t("\nSSN/TIN: "); d.v(p.ssn, "ssn"); d.t("   Date of birth: "); d.v(fmt_date(p.dob, "long"), "date_of_birth"); d.t("\nHome address: "); put_address(d, a); d.t("\nDaytime phone: "); d.v(p.phone, "phone_number")
    d.t("\n\n2. Delivering firm\nFirm name: "); d.v(rng.choice(BANKS[3:] + FIRMS), "company"); d.t("   DTC #: " + str(rng.randint(100, 9999)) + "\nAccount number at delivering firm: "); d.v(f"{rng.randint(100, 999)}-{rng.randint(100000, 999999)}", "account_number")
    d.t(f"\nAccount type: {rng.choice(['Individual', 'Rollover IRA', 'Joint Tenants'])}\n\n3. Transfer instructions: [X] Full transfer in kind  [ ] Partial\nSecurities: ")
    d.t(", ".join(f"{rng.randint(5, 400)} sh {t}" for t in rng.sample(["VTI", "IJR", "GOOGL", "BRK.B", "TIP", "VXUS"], 3)))
    d.t("\n\nNew account number: "); d.v(f"{rng.choice(['A', 'R'])}{rng.randint(10**7, 10**8 - 1)}", "account_number"); d.t("\nSignature of owner ____________  Date: "); d.v(fmt_date(rand_date(rng, 2026, 2027), "us"), "date"); d.t("\n")
    return "brokerage_statement", d

def gen_fix(rng, P):
    p = Person(rng, P); d = Doc(); S = "|"
    d.t("# FIX 4.4 execution reports, drop copy (| = SOH)\n")
    accnt = f"{rng.randint(10**6, 10**7)}"
    for _ in range(rng.randint(2, 4)):
        d.t(f"8=FIX.4.4{S}9={rng.randint(180, 320)}{S}35=8{S}49=EXECBRKR{S}56=CLIENT{rng.randint(1, 9)}{S}52="); d.v(f"{rand_date(rng, 2026, 2027).strftime('%Y%m%d')}-{rng.randint(13, 20):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}.{rng.randint(0, 999):03d}", "date_time")
        d.t(f"{S}1="); d.v(accnt, "account_number"); d.t(f"{S}11=ORD{rng.randint(10**5, 10**6)}{S}17=EX{serial(rng)}{S}55={rng.choice(['IBM', 'T', 'NKE', 'PFE'])}{S}54={rng.choice([1, 2])}{S}38={rng.randint(1, 900)}{S}31={rng.uniform(10, 300):.2f}{S}")
        if rng.random() < 0.6: d.t(f"448="); d.v(p.full, "name"); d.t(f"{S}447=D{S}452=3{S}")
        d.t(f"10={rng.randint(100, 999)}{S}\n")
    d.t("# account owner on file: "); d.v(p.full, "name"); d.t(", "); d.v(p.work_email or p.personal_email, "email"); d.t("\n")
    return "trade_confirmation", d

def gen_w2_extract(rng, P):
    co = rng.choice(P.company); d = Doc(); e = ein(rng)
    d.t(f"W-2 PREP EXTRACT, tax year 2025, employer "); d.v(co, "company"); d.t(" (EIN "); d.v(e, "tax_id"); d.t(")\n")
    d.t("EMP_SSN,EMP_FIRST,EMP_LAST,ADDR1,CITY,ST,ZIP,BOX1_WAGES,BOX2_FIT,BOX12_CODE,BOX12_AMT,STATE_ID\n")
    for _ in range(rng.randint(3, 7)):
        p = Person(rng, P); a = Address(rng, P); w = rng.uniform(25000, 220000)
        d.v(p.ssn.replace("-", ""), "ssn"); d.t(","); d.v(p.first.upper(), "first_name"); d.t(","); d.v(p.last.upper(), "last_name"); d.t(',"'); d.v(a.street.upper(), "street_address"); d.t('",')
        d.v(a.city.upper(), "city"); d.t(","); d.v(a.state, "state"); d.t(","); d.v(a.zip, "postcode"); d.t(f",{w:.2f},{w * .16:.2f},{rng.choice(['D', 'DD', 'W'])},{rng.uniform(500, 20000):.2f},"); d.v(f"{rng.randint(10**7, 10**8)}", "tax_id"); d.t("\n")
    return "tax_w2", d

def gen_1099_br(rng, P):
    p = Person(rng, P); a = Address(rng, P); d = Doc(); kind = rng.choice(["1099-B", "1099-R"]); payer = rng.choice(FIRMS + INSURERS)
    d.t(f"{kind} {'Proceeds From Broker and Barter Exchange Transactions' if kind == '1099-B' else 'Distributions From Pensions, Annuities, Retirement'} — 2025\n")
    d.t("Payer: "); d.v(payer, "company"); d.t("  Payer TIN "); d.v(ein(rng), "tax_id"); d.t("\nRecipient: "); d.v(p.full, "name"); d.t("  Recipient TIN "); d.v(f"***-**-{p.ssn[-4:]}", "ssn")
    d.t("\n"); put_address(d, a, style="lines"); d.t("\nAccount: "); d.v(acct(rng, 8, 10), "account_number"); d.t("\n\n")
    if kind == "1099-B":
        d.t("1a Description       1b Acquired   1c Sold       1d Proceeds   1e Basis\n")
        for _ in range(rng.randint(2, 4)):
            d.t(f"{rng.randint(1, 300)} SH {rng.choice(['QQQ', 'AMD', 'VOO', 'DIS']):<10}  "); d.v(fmt_date(rand_date(rng, 2020, 2024), "us"), "date"); d.t("  "); d.v(fmt_date(rand_date(rng, 2025, 2025), "us"), "date"); d.t(f"  {rng.uniform(500, 40000):>10,.2f}  {rng.uniform(500, 40000):>10,.2f}\n")
    else:
        d.t(f"1 Gross distribution {money(rng, 2000, 90000)}\n2a Taxable amount {money(rng, 2000, 90000)}\n7 Distribution code 7\n")
    return "tax_1099", d

def gen_beneficiary(rng, P):
    p = Person(rng, P); d = Doc(); a = Address(rng, P)
    d.v(rng.choice(INSURERS), "company"); d.t(" — Change of Beneficiary / Death Claim Statement\n\nPolicy no. "); d.v(f"L{rng.randint(10**7, 10**8)}", "customer_id")
    d.t("\nInsured: "); d.v(p.full, "name"); d.t("   DOB "); d.v(fmt_date(p.dob, "us"), "date_of_birth"); d.t("   SSN "); d.v(p.ssn, "ssn"); d.t("\nDate of death: "); d.v(fmt_date(rand_date(rng, 2026, 2027), "us"), "date")
    d.t("   Cause: natural causes\n\nClaimant / primary beneficiary\nName: "); b = Person(rng, P); d.v(b.full, "name"); d.t("   Relationship: "); d.t(rng.choice(["spouse", "child", "sibling"]))
    d.t("\nAddress: "); put_address(d, a); d.t("\nPhone: "); d.v(b.mobile, "phone_number"); d.t("   Email: "); d.v(b.personal_email, "email"); d.t("\nBeneficiary SSN: "); d.v(b.ssn, "ssn")
    d.t("\nPayment election: [X] EFT  Bank: "); d.v(rng.choice(BANKS[3:]), "company"); d.t("  Routing "); d.v(aba(rng), "bank_routing_number"); d.t("  Acct "); d.v(acct(rng), "account_number")
    d.t("\nFuneral home assignment: "); d.v(rng.choice(P.company), "company"); d.t(f" — ${money(rng, 4000, 15000)}\nExaminer: "); ex = Person(rng, P); d.v(ex.full, "name"); d.t(", claim file CF-" + str(rng.randint(10**5, 10**6)) + "\n")
    return "insurance_claim", d

def gen_lease(rng, P):
    ll = rng.choice(P.company); t = Person(rng, P); g = Person(rng, P); d = Doc(); a = Address(rng, P); s = rand_date(rng, 2026, 2027)
    d.t("RESIDENTIAL LEASE AGREEMENT\n\nLandlord: "); d.v(ll + " Property Management", "company"); d.t("\nTenant(s): "); d.v(t.full, "name"); d.t(" (DOB "); d.v(fmt_date(t.dob, "us"), "date_of_birth"); d.t(")\nPremises: ")
    put_address(d, a); d.t("\nTerm: 12 months commencing "); d.v(fmt_date(s, "long"), "date"); d.t(f"\nMonthly rent: ${rng.randint(9, 45) * 100:,}, due on the 1st. Security deposit: ${rng.randint(9, 45) * 100:,}, held at ")
    d.v(rng.choice(BANKS[3:]), "company"); d.t(", escrow account "); d.v(acct(rng), "account_number"); d.t(".\n\nGUARANTY. ")
    d.v(g.full, "name"); d.t(", residing at "); put_address(d, Address(rng, P)); d.t(", SSN "); d.v(g.ssn, "ssn"); d.t(", unconditionally guarantees the Tenant's obligations.\n")
    d.t("Vehicles: "); d.v(plate(rng), "license_plate"); d.t(f" ({rng.choice(['blue', 'grey', 'white'])} sedan). Pets: none.\nEmergency contact for Tenant: "); e = Person(rng, P); d.v(e.full, "name"); d.t(" "); d.v(e.phone, "phone_number")
    d.t("\n\nTenant signature ______________  Date "); d.v(fmt_date(s - dt.timedelta(days=rng.randint(3, 30)), "us"), "date"); d.t("\n")
    return "contract", d

def gen_ops_csv(rng, P):
    d = Doc(); kind = rng.choice(["chargebacks", "wires", "aml"])
    if kind == "chargebacks":
        d.t("case_id\topened\tcardholder\tcard_last4\treason_code\tamount\tmerchant\tcustomer_email\n")
        for _ in range(rng.randint(4, 9)):
            p = Person(rng, P); d.t(f"CB{rng.randint(10**5, 10**6)}\t"); d.v(fmt_date(rand_date(rng, 2026, 2027), "iso"), "date"); d.t("\t"); d.v(p.full, "name"); d.t("\t")
            d.v(card(rng, False)[-4:], "credit_debit_card"); d.t(f"\t{rng.choice(['10.4', '13.1', '4837', '4853'])}\t{rng.uniform(5, 3000):.2f}\t"); d.v(rng.choice(P.company), "company"); d.t("\t"); d.v(p.personal_email, "email"); d.t("\n")
    elif kind == "wires":
        d.t("wire_ref;value_date;orig_name;orig_acct;bene_name;bene_bank_bic;bene_acct;amount_usd;operator\n")
        op = Person(rng, P)
        for _ in range(rng.randint(4, 8)):
            o, b = Person(rng, P), Person(rng, P)
            d.t(f"W{rng.randint(10**7, 10**8)};"); d.v(fmt_date(rand_date(rng, 2026, 2027), "us"), "date"); d.t(";"); d.v(o.full, "name"); d.t(";"); d.v(acct(rng), "account_number"); d.t(";")
            d.v(b.full, "name"); d.t(";"); d.v(bic(rng), "swift_bic"); d.t(";")
            if rng.random() < 0.5: d.v(iban(rng, grouped=False), "iban")
            else: d.v(acct(rng), "account_number")
            d.t(f";{rng.uniform(1000, 500000):.2f};"); d.v(op.handle, "user_name"); d.t("\n")
    else:
        d.t("alert_id,created,customer_id,customer_name,rule,score,ssn_last4,ip,analyst\n")
        an = Person(rng, P)
        for _ in range(rng.randint(4, 8)):
            p = Person(rng, P)
            d.t(f"AML-{rng.randint(10**4, 10**5)},"); d.v(iso_ts(rng), "date_time"); d.t(","); d.v(f"CU{rng.randint(10**6, 10**7)}", "customer_id"); d.t(',"'); d.v(f"{p.last}, {p.first}", "name"); d.t('",')
            d.t(f"{rng.choice(['STRUCTURING', 'RAPID_MOVEMENT', 'HIGH_RISK_GEO'])},{rng.randint(40, 99)},"); d.v(p.ssn[-4:], "ssn"); d.t(","); d.v(ipv4(rng), "ipv4"); d.t(","); d.v(an.full, "name"); d.t("\n")
    return "csv_export", d

GENERATORS = [(gen_uk_statement, 16), (gen_loan_json, 15), (gen_corp_kyc, 15), (gen_vat_invoice, 15), (gen_mt103_f, 14), (gen_camt053, 14), (gen_nacha_web, 12),
              (gen_acats, 14), (gen_fix, 12), (gen_w2_extract, 13), (gen_1099_br, 13), (gen_beneficiary, 15), (gen_lease, 12), (gen_ops_csv, 20)]

def build(seed=SEED):
    rng = random.Random(seed); P = Pools("heldout"); rows = []
    plan = [g for g, n in GENERATORS for _ in range(n)]; rng.shuffle(plan)
    for i, g in enumerate(plan):
        doc_type, d = g(rng, P); text, spans = d.build()
        rows.append({"id": f"heldout_finance_v2_{i:04d}", "source": "synthetic_finance_v2_heldout", "domain": "finance",
                     "fmt": "unstructured" if doc_type == "contract" else "structured", "doc_type": doc_type, "text": text, "spans": spans})
    return rows

if __name__ == "__main__":
    out = os.path.join(ROOT, "data", "eval", "heldout_finance_v2.jsonl"); rows = build()
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} docs -> {os.path.relpath(out, ROOT)}")
