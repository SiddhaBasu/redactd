"""FINANCE pack v2, DEV split. Templates + seeded random values, no LLM.

    python data/tools/gen_finance.py         -> data/eval/dev_finance_v2.jsonl (200 docs, seed 20261219)

Gold policy (also in research/data/DATASHEET.md), following the existing finance sets:
  gold direct   names of people (name / first_name / last_name), emails, phones, street addresses, SSNs, EINs and
                other tax IDs (tax_id), dates of birth, passport / driver's licence numbers, account / loan / card
                numbers (masked ones too), IBANs, BICs (swift_bic), ABA routing numbers, CVVs, customer / member IDs,
                insurance policy numbers (customer_id: they identify the policyholder), VINs, licence plates, IPs
  gold indirect company names (employers, counterparties, payers; banks are companies too), city / state / postcode /
                country, occupation, employment status, specific calendar dates, times and timestamps
  NOT gold      amounts, balances, rates, tickers, CUSIPs / ISINs of securities, invoice / PO / claim / trade /
                message / batch / end-to-end references, form box numbers, tax years and reporting periods, bank
                product names, generic roles ("Borrower", "Account Holder")
The held-out finance set is made by a different generator (different templates, the other half of the value pools)
and lives only on claude/research-heldout.
"""
from __future__ import annotations
import datetime as dt, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth_common import *  # noqa: F401,F403
from synth_common import ROOT

SEED = 20261219
BANKS = ["First Larkfield Bank", "Harbourline Savings", "Copper Valley Credit Union", "Granite Trust Bank", "Meadowgate National Bank",
         "Bayfront Federal", "Ironhill Bank & Trust", "Crescent Mutual Bank"]  # fictional
TICKERS = [("VTI", "Vanguard Total Stock Market ETF"), ("AAPL", "Apple Inc."), ("MSFT", "Microsoft Corp."), ("BND", "Vanguard Total Bond Market ETF"),
           ("JNJ", "Johnson & Johnson"), ("XOM", "Exxon Mobil Corp."), ("SPY", "SPDR S&P 500 ETF Trust"), ("KO", "Coca-Cola Co.")]

def N(p): return (p.full, "name")
def Dt(rng, y0=2025, y1=2026, style=None):
    x = rand_date(rng, y0, y1); return (fmt_date(x, style) if style else any_date(rng, x), "date")
def cusip(rng): return "".join(rng.choice("0123456789ABCDEFGHJKLMNPQRSTUVWXYZ") for _ in range(8)) + str(rng.randint(0, 9))

def gen_bank_statement(rng, P):
    p = Person(rng, P); a = Address(rng, P); bank = rng.choice(BANKS); d = Doc(); an = acct(rng, 10, 12)
    d.v(bank, "company").t("\nAccount Statement\n\n"); d.v(p.full.upper(), "name").t("\n"); put_address(d, a, style="lines"); d.t("\n\n")
    d0 = rand_date(rng, 2025, 2026); d1 = d0 + dt.timedelta(days=30)
    d.t("Statement period: "); d.v(fmt_date(d0, "short"), "date"); d.t(" - "); d.v(fmt_date(d1, "short"), "date"); d.t("\n")
    d.t(f"{rng.choice(['Everyday Checking', 'Premier Savings', 'Advantage Plus Checking'])}  Account number: "); d.v(an, "account_number"); d.t("\n")
    d.t("Routing number: "); d.v(aba(rng), "bank_routing_number"); d.t("\n\n")
    bal = rng.uniform(500, 20000); d.t(f"Beginning balance  ${bal:,.2f}\n\nDATE   DESCRIPTION                                   AMOUNT     BALANCE\n")
    emp = rng.choice(P.company); payee = Person(rng, P)
    items = [lambda: ("DIRECT DEP ", (emp.upper(), "company"), " PAYROLL", +rng.uniform(1500, 6000)),
             lambda: ("ZELLE TO ", (payee.full.upper(), "name"), f" CONF# {serial(rng)}", -rng.uniform(20, 400)),
             lambda: ("POS PURCHASE GROCERY OUTLET #", None, str(rng.randint(100, 999)), -rng.uniform(10, 180)),
             lambda: ("ACH DEBIT LOAN PMT ", None, f"REF {rng.randint(10**8, 10**9)}", -rng.uniform(200, 1500)),
             lambda: ("ATM WITHDRAWAL ", (rng.choice(P.city)[0].upper(), "city"), "", -rng.choice([40, 60, 100, 200])),
             lambda: ("CHECK #", None, str(rng.randint(1000, 1999)), -rng.uniform(50, 900)),
             lambda: ("MONTHLY SERVICE FEE", None, "", -12.0)]
    x = d0
    for _ in range(rng.randint(5, 10)):
        x += dt.timedelta(days=rng.randint(1, 4))
        pre, val, post, amt = rng.choice(items)(); bal += amt
        d.v(f"{x.month:02d}/{x.day:02d}", "date"); d.t("  " + pre)
        if val: d.v(*val)
        d.t(post); d.t(f"  {amt:,.2f}  {bal:,.2f}\n")
    d.t(f"\nEnding balance  ${bal:,.2f}\nQuestions? Call {rng.choice(['1-800', '1-888'])}-{rng.randint(200, 999)}-{rng.randint(1000, 9999)} (customer service line).\n")
    return "bank_statement", d

def gen_loan_app(rng, P):
    p = Person(rng, P); co = Person(rng, P); a = Address(rng, P); d = Doc(); emp = rng.choice(P.company)
    d.t(f"{rng.choice(['UNIFORM RESIDENTIAL LOAN APPLICATION', 'Personal Loan Application', 'Mortgage Pre-Approval Request'])}\n")
    d.t(f"Lender: "); d.v(rng.choice(BANKS), "company"); d.t(f"   Loan #: "); d.v(str(rng.randint(10**9, 10**10 - 1)), "account_number"); d.t("\n\nSection 1: Borrower Information\n")
    d.t("Name: "); d.v(p.full, "name"); d.t("\nSocial Security Number: "); d.v(p.ssn, "ssn")
    d.t("\nDate of Birth: "); d.v(fmt_date(p.dob, "us"), "date_of_birth"); d.t("\nCitizenship: U.S. Citizen\n")
    d.t("Marital status: " + rng.choice(["Married", "Unmarried", "Separated"]) + "   Dependents: " + str(rng.randint(0, 4)) + "\n")
    d.t("Current address: "); put_address(d, a); d.t(f"  (Own, {rng.randint(1, 15)} yrs)\n")
    d.t("Home phone: "); d.v(p.phone, "phone_number"); d.t("   Email: "); d.v(p.personal_email, "email"); d.t("\n\n")
    d.t("Section 2: Employment and Income\nEmployer: "); d.v(emp, "company"); d.t("   Position: "); d.v(rng.choice(TITLES), "occupation")
    d.t("\nStart date: "); d.v(any_date(rng, rand_date(rng, 2010, 2024)), "date"); d.t(f"   Gross monthly income: ${money(rng, 4000, 22000)}\n\n")
    if rng.random() < 0.6:
        d.t("Co-Borrower: "); d.v(co.full, "name"); d.t("   SSN: "); d.v(co.ssn, "ssn"); d.t("   DOB: "); d.v(fmt_date(co.dob, "us"), "date_of_birth"); d.t("\n\n")
    d.t("Section 3: Assets\n")
    d.t(f"Checking at "); d.v(rng.choice(BANKS), "company"); d.t(", acct ending "); d.v(acct(rng, 4, 4), "account_number"); d.t(f": ${money(rng, 2000, 90000)}\n")
    d.t(f"401(k) balance: ${money(rng, 10000, 400000)}\n\nSection 4: Loan and Property\nLoan amount: ${money(rng, 50000, 900000, False)}   Term: 30 yr fixed   Rate: {rng.uniform(5.5, 7.5):.3f}%\n")
    d.t("Property address: "); put_address(d, Address(rng, P)); d.t("\n\n")
    d.t("Signature: ______________   Date: "); d.v(any_date(rng, rand_date(rng, 2026, 2026)), "date"); d.t("\n")
    return "loan_application", d

def gen_kyc(rng, P):
    p = Person(rng, P); a = Address(rng, P); d = Doc()
    d.v(rng.choice(BANKS), "company"); d.t(" — Account Opening / Know Your Customer Form\n\n")
    fields = [("Full legal name", N(p)), ("Date of birth", (fmt_date(p.dob, rng.choice(["us", "iso"])), "date_of_birth")),
              ("Nationality", (rng.choice(["United States", "Canada", "Ireland", "Mexico", "India"]), "country")),
              ("Taxpayer ID (SSN/ITIN)", (p.ssn, "ssn")),
              ("ID type / number", None), ("Occupation", (rng.choice(TITLES), "occupation")), ("Employer", (rng.choice(P.company), "company")),
              ("Mobile", (p.mobile, "phone_number")), ("Email", (p.personal_email, "email"))]
    for k, v in fields:
        d.t(f"{k}: ")
        if k == "ID type / number":
            if rng.random() < 0.5: d.t("US Passport / "); d.v(passport(rng), "passport_number"); d.t(" (exp. "); d.v(any_date(rng, rand_date(rng, 2027, 2034)), "date"); d.t(")")
            else: d.t(f"Driver's license ({a.state}) / "); d.v(dl_number(rng), "driver_license_number")
        else: d.v(*v)
        d.t("\n")
    d.t("Residential address: "); put_address(d, a); d.t("\n")
    d.t(f"Source of funds: {rng.choice(['Salary', 'Business income', 'Inheritance', 'Sale of property'])}\n")
    d.t(f"Expected monthly deposits: {rng.choice(['< $5,000', '$5,000-$25,000', '> $25,000'])}\nPEP: No   Sanctions screening: Clear\n")
    d.t("Customer ID assigned: "); d.v(f"{rng.choice(['C', 'CUST-', 'KYC'])}{rng.randint(100000, 9999999)}", "customer_id"); d.t("\n")
    d.t("Session IP: "); d.v(ipv4(rng), "ipv4"); d.t("   Submitted: "); d.v(fmt_date(rand_date(rng, 2026, 2026), "iso") + "T" + f"{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}Z", "date_time"); d.t("\n")
    return "kyc_form", d

def gen_invoice(rng, P):
    sup, cust = rng.sample(P.company, 2); contact = Person(rng, P, company_domain(sup, rng)); billto = Person(rng, P, company_domain(cust, rng)); d = Doc()
    d.v(sup, "company"); d.t("\n"); put_address(d, Address(rng, P), style="lines"); d.t("\nEIN "); d.v(ein(rng), "tax_id"); d.t("\n\n")
    d.t(f"INVOICE  INV-{rng.randint(2026000, 2026999)}\nInvoice date: "); d.v(any_date(rng, rand_date(rng, 2026, 2026)), "date")
    d.t("   Due: "); d.v(any_date(rng, rand_date(rng, 2026, 2026)), "date"); d.t(f"   PO: PO-{rng.randint(10000, 99999)}\n\nBill to: "); d.v(billto.full, "name"); d.t(", "); d.v(cust, "company"); d.t("\n")
    put_address(d, Address(rng, P), style="lines"); d.t("\n\n")
    tot = 0
    for _ in range(rng.randint(2, 5)):
        q = rng.randint(1, 40); u = round(rng.uniform(20, 1800), 2); tot += q * u
        d.t(f"{rng.choice(['Consulting hours', 'SKU-4410 widget kit', 'Annual licence', 'Freight', 'Onsite support'])}  {q} x ${u:,.2f} = ${q * u:,.2f}\n")
    d.t(f"\nTotal due: ${tot:,.2f}\n\nRemit to: "); d.v(rng.choice(BANKS), "company"); d.t("  ABA "); d.v(aba(rng), "bank_routing_number"); d.t("  Acct "); d.v(acct(rng), "account_number")
    if rng.random() < 0.4: d.t("\nInternational: IBAN "); d.v(iban(rng), "iban"); d.t("  BIC "); d.v(bic(rng), "swift_bic")
    d.t("\nQuestions: "); d.v(contact.full, "name"); d.t(", "); d.v(contact.work_email, "email"); d.t("\n")
    return "invoice", d

def gen_mt103(rng, P):
    a, b = Person(rng, P), Person(rng, P); aa, ba = Address(rng, P), Address(rng, P); d = Doc()
    s_bic, r_bic = bic(rng), bic(rng)
    d.t("{1:F01"); d.v(s_bic[:8] + "AXXX", "swift_bic"); d.t(f"{rng.randint(1000, 9999)}{rng.randint(100000, 999999)}}}{{2:I103")
    d.v(r_bic[:8] + "XXXX", "swift_bic"); d.t("N}{4:\n")
    d.t(f":20:{rng.choice(['TRF', 'REF', 'FT'])}{rng.randint(10**9, 10**10)}\n:23B:CRED\n:32A:")
    vd = rand_date(rng, 2026, 2026); d.v(vd.strftime("%y%m%d"), "date"); d.t(f"{rng.choice(['USD', 'EUR', 'GBP'])}{rng.uniform(1000, 250000):.2f}".replace(".", ",") + "\n")
    d.t(":50K:/")
    if rng.random() < 0.5: d.v(iban(rng, grouped=False), "iban")
    else: d.v(acct(rng), "account_number")
    d.t("\n"); d.v(a.full.upper(), "name"); d.t("\n"); d.v(aa.street.upper(), "street_address"); d.t("\n"); d.v(aa.city.upper(), "city"); d.t(" "); d.v(aa.state, "state"); d.t(" "); d.v(aa.zip, "postcode"); d.t("\n")
    d.t(":52A:"); d.v(s_bic, "swift_bic"); d.t("\n:57A:"); d.v(r_bic, "swift_bic"); d.t("\n:59:/");
    if rng.random() < 0.6: d.v(iban(rng, grouped=False), "iban")
    else: d.v(acct(rng), "account_number")
    d.t("\n"); d.v(b.full.upper(), "name"); d.t("\n"); d.v(ba.street.upper(), "street_address"); d.t("\n"); d.v(ba.city.upper(), "city"); d.t("\n")
    d.t(f":70:INV {rng.randint(1000, 9999)} {rng.choice(['CONSULTING', 'TUITION', 'PROPERTY DEPOSIT', 'INVOICE PMT'])}\n:71A:{rng.choice(['SHA', 'OUR', 'BEN'])}\n-}}")
    return "swift_mt103", d

def gen_iso20022(rng, P):
    a, b = Person(rng, P), Person(rng, P); aa = Address(rng, P); d = Doc(); kind = rng.choice(["pacs.008", "pain.001"])
    d.t(f'<?xml version="1.0" encoding="UTF-8"?>\n<Document xmlns="urn:iso:std:iso:20022:tech:xsd:{kind}.001.0{rng.choice([8, 9])}">\n')
    d.t(f"  <GrpHdr>\n    <MsgId>MSG{rng.randint(10**9, 10**10)}</MsgId>\n    <CreDtTm>"); d.v(f"{fmt_date(rand_date(rng, 2026, 2026), 'iso')}T{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}:00", "date_time"); d.t("</CreDtTm>\n    <NbOfTxs>1</NbOfTxs>\n  </GrpHdr>\n")
    d.t(f"  <CdtTrfTxInf>\n    <PmtId><EndToEndId>E2E-{rng.randint(10**7, 10**8)}</EndToEndId></PmtId>\n    <IntrBkSttlmAmt Ccy=\"EUR\">{rng.uniform(100, 90000):.2f}</IntrBkSttlmAmt>\n")
    d.t("    <Dbtr>\n      <Nm>"); d.v(a.full, "name"); d.t("</Nm>\n      <PstlAdr><StrtNm>")
    d.v(aa.street, "street_address"); d.t("</StrtNm><TwnNm>"); d.v(aa.city, "city"); d.t("</TwnNm><PstCd>"); d.v(aa.zip, "postcode"); d.t("</PstCd><Ctry>US</Ctry></PstlAdr>\n    </Dbtr>\n")
    d.t("    <DbtrAcct><Id><IBAN>"); d.v(iban(rng, grouped=False), "iban"); d.t("</IBAN></Id></DbtrAcct>\n")
    d.t("    <DbtrAgt><FinInstnId><BICFI>"); d.v(bic(rng), "swift_bic"); d.t("</BICFI></FinInstnId></DbtrAgt>\n")
    d.t("    <CdtrAgt><FinInstnId><BICFI>"); d.v(bic(rng), "swift_bic"); d.t("</BICFI></FinInstnId></CdtrAgt>\n")
    d.t("    <Cdtr><Nm>");
    if rng.random() < 0.5: d.v(b.full, "name")
    else: d.v(rng.choice(P.company), "company")
    d.t("</Nm></Cdtr>\n    <CdtrAcct><Id><IBAN>"); d.v(iban(rng, grouped=False), "iban"); d.t("</IBAN></Id></CdtrAcct>\n")
    d.t(f"    <RmtInf><Ustrd>Invoice {rng.randint(1000, 9999)} / contract C-{rng.randint(100, 999)}</Ustrd></RmtInf>\n  </CdtTrfTxInf>\n</Document>\n")
    return "iso20022_xml", d

def gen_nacha(rng, P):
    co = rng.choice(P.company); d = Doc(); odfi = aba(rng)
    # fixed-width 94-char records; gold covers the trimmed value inside each padded field
    def field(val, width, label=None, right=False):
        pad = " " * (width - len(val))
        if right: d.t(pad); d.v(val, label)
        else: d.v(val, label); d.t(pad)
    d.t("101 "); field(odfi, 9, "bank_routing_number"); d.t(" " + str(rng.randint(10**8, 10**9 - 1)) + rand_date(rng, 2026, 2026).strftime("%y%m%d") + "1200A094101")
    d.t(f"{'DEST BANK':<23}"); field(co.upper()[:23].strip(), 23, "company"); d.t("        \n")
    eid = ein(rng).replace("-", "")
    d.t("5200"); field(co.upper()[:16].strip(), 16, "company"); d.t(" " * 20 + "1"); d.v(eid, "tax_id"); d.t(f"PPD{'PAYROLL':<10}");
    eff = rand_date(rng, 2026, 2026); d.v(eff.strftime("%y%m%d"), "date"); d.t(eff.strftime("%y%m%d") + "   1" + odfi[:8] + "0000001\n")
    for i in range(rng.randint(2, 6)):
        p = Person(rng, P); r = aba(rng); acc = acct(rng, 6, 14)
        d.t(f"6{rng.choice(['22', '32'])}"); d.v(r, "bank_routing_number"); field(acc, 17, "account_number"); d.t(f"{rng.randint(10000, 999999):010d}")
        field(p.emp_id[:15], 15, "employee_id"); field(p.full.upper()[:22].strip(), 22, "name"); d.t("  0" + odfi[:8] + f"{i + 1:07d}\n")
    d.t("8200" + "0" * 6 + " " * 60 + odfi[:8] + "0000001\n9000001000001" + "0" * 30 + " " * 39 + "\n")
    return "nacha_ach", d

def gen_brokerage(rng, P):
    p = Person(rng, P); a = Address(rng, P); d = Doc(); firm = rng.choice(["Kestrel Ridge Securities", "Bramble Point Brokerage", "Tamsin & Lowe Wealth"])
    d.v(firm, "company"); d.t(" — Quarterly Investment Statement (Q" + str(rng.randint(1, 4)) + " 2026)\n\n")
    d.v(p.full, "name"); d.t("\n"); put_address(d, a, style="lines"); d.t("\n\nAccount: "); d.v(f"{rng.choice(['X', 'Z', '6'])}{rng.randint(10**7, 10**8 - 1)}", "account_number")
    d.t(f"   Type: {rng.choice(['Individual TOD', 'Joint WROS', 'Roth IRA', 'Traditional IRA'])}\nFinancial advisor: "); adv = Person(rng, P); d.v(adv.full, "name"); d.t(" ("); d.v(adv.phone, "phone_number"); d.t(")\n\n")
    d.t("Holdings\nSymbol  Description                         CUSIP       Qty      Price     Value\n")
    for t, desc in rng.sample(TICKERS, rng.randint(3, 6)):
        q = rng.randint(5, 900); pr = rng.uniform(20, 480)
        d.t(f"{t:<7} {desc:<35} {cusip(rng)}  {q:>6}  {pr:>8.2f}  {q * pr:>10,.2f}\n")
    d.t(f"\nDividends this period: ${money(rng, 10, 3000)}   Realized gain/loss: ${money(rng, -5000, 9000)}\n")
    d.t("Trusted contact: "); tc = Person(rng, P); d.v(tc.full, "name"); d.t(", "); d.v(tc.mobile, "phone_number"); d.t("\n")
    return "brokerage_statement", d

def gen_trade_confirm(rng, P):
    p = Person(rng, P); d = Doc(); t, desc = rng.choice(TICKERS)
    d.t("TRADE CONFIRMATION\n"); d.v(rng.choice(["Kestrel Ridge Securities", "Bramble Point Brokerage"]), "company"); d.t(", Member FINRA/SIPC\n\n")
    d.t("Account holder: "); d.v(p.full, "name"); d.t("   Account no.: "); d.v(f"{rng.randint(1000, 9999)}-{rng.randint(1000, 9999)}", "account_number"); d.t("\n")
    td = rand_date(rng, 2026, 2026)
    d.t("Trade date: "); d.v(fmt_date(td, "us"), "date"); d.t("   Settlement date: "); d.v(fmt_date(td + dt.timedelta(days=1), "us"), "date"); d.t("   Time: "); d.v(f"{rng.randint(9, 15):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d} ET", "time"); d.t("\n")
    q = rng.randint(1, 500); pr = rng.uniform(10, 500)
    d.t(f"Action: {rng.choice(['BOUGHT', 'SOLD'])}  {q} {t} ({desc})  CUSIP {cusip(rng)}\nPrice: ${pr:,.4f}   Principal: ${q * pr:,.2f}   Commission: $0.00   Reg fee: $0.0{rng.randint(1, 9)}\n")
    d.t(f"Capacity: Agent   Order ID: {serial(rng)}   Exec venue: {rng.choice(['NYSE', 'NASDAQ', 'ARCX'])}\n")
    d.t("Rep code: "); d.t(f"R{rng.randint(10, 99)}   Questions: call your advisor "); adv = Person(rng, P); d.v(adv.full, "name"); d.t(" at "); d.v(adv.phone, "phone_number"); d.t(".\n")
    return "trade_confirmation", d

def gen_w2(rng, P):
    p = Person(rng, P); a = Address(rng, P); co = rng.choice(P.company); ca = Address(rng, P); d = Doc(); w = rng.uniform(30000, 240000)
    d.t("Form W-2 Wage and Tax Statement 2025\n\n")
    d.t("a Employee's social security number: "); d.v(p.ssn, "ssn"); d.t("\nb Employer identification number (EIN): "); d.v(ein(rng), "tax_id")
    d.t("\nc Employer's name, address, and ZIP code: "); d.v(co, "company"); d.t(", "); put_address(d, ca)
    d.t(f"\nd Control number: {rng.randint(10000, 99999)}\ne Employee's first name and initial / Last name: "); d.v(p.first, "first_name"); d.t(f" {rng.choice('ABCDEJKLMRST')}. "); d.v(p.last, "last_name")
    d.t("\nf Employee's address and ZIP code: "); put_address(d, a)
    d.t(f"\n1 Wages, tips, other compensation: {w:,.2f}\n2 Federal income tax withheld: {w * 0.17:,.2f}\n3 Social security wages: {w:,.2f}\n4 Social security tax withheld: {w * 0.062:,.2f}\n")
    d.t(f"5 Medicare wages and tips: {w:,.2f}\n6 Medicare tax withheld: {w * 0.0145:,.2f}\n12a D {rng.uniform(1000, 23000):,.2f}\n15 State: {a.state}  Employer's state ID: ")
    d.v(f"{rng.randint(100, 999)}-{rng.randint(1000, 9999)}-{rng.randint(1, 9)}", "tax_id"); d.t(f"\n16 State wages: {w:,.2f}\n17 State income tax: {w * 0.05:,.2f}\n")
    return "tax_w2", d

def gen_1099(rng, P):
    p = Person(rng, P); a = Address(rng, P); payer = rng.choice(BANKS + P.company); d = Doc(); kind = rng.choice(["1099-INT", "1099-NEC", "1099-DIV", "1099-MISC"])
    d.t(f"Form {kind} (2025)\nPAYER'S name, street address, city, state, ZIP: "); d.v(payer, "company"); d.t(", "); put_address(d, Address(rng, P))
    d.t("\nPAYER'S TIN: "); d.v(ein(rng), "tax_id"); d.t("   RECIPIENT'S TIN: ")
    d.v(rng.choice([p.ssn, f"XXX-XX-{p.ssn[-4:]}"]), "ssn")
    d.t("\nRECIPIENT'S name: "); d.v(p.full, "name"); d.t("\nStreet address: "); d.v(a.street, "street_address"); d.t("\nCity, state, ZIP: "); d.v(a.city, "city"); d.t(", "); d.v(a.state, "state"); d.t(" "); d.v(a.zip, "postcode")
    d.t("\nAccount number (see instructions): "); d.v(acct(rng, 6, 10), "account_number")
    box = {"1099-INT": "1 Interest income", "1099-NEC": "1 Nonemployee compensation", "1099-DIV": "1a Total ordinary dividends", "1099-MISC": "3 Other income"}[kind]
    d.t(f"\n{box}: ${money(rng, 50, 90000)}\n4 Federal income tax withheld: ${money(rng, 0, 2000)}\nFATCA filing requirement: [ ]\n")
    return "tax_1099", d

def gen_claim(rng, P):
    p = Person(rng, P); a = Address(rng, P); d = Doc(); ins = rng.choice(["Fernhill Mutual Insurance", "Oakridge Casualty Co.", "Harrier Life & General"])
    kind = rng.choice(["auto", "home", "health"])
    d.v(ins, "company"); d.t(f" — {kind.title()} Claim Form\nClaim no.: CLM-{rng.randint(10**6, 10**7)}\n\nPolicyholder: "); d.v(p.full, "name")
    d.t("\nPolicy number: "); d.v(f"{rng.choice(['AUT', 'HOM', 'HLT', 'P'])}-{rng.randint(10**6, 10**8)}", "customer_id")
    d.t("\nDate of birth: "); d.v(fmt_date(p.dob, "us"), "date_of_birth"); d.t("\nPhone: "); d.v(p.phone, "phone_number"); d.t("   Email: "); d.v(p.personal_email, "email")
    d.t("\nAddress: "); put_address(d, a); d.t("\n\nDate of loss: "); d.v(any_date(rng, rand_date(rng, 2026, 2026)), "date"); d.t("   Time: "); d.v(rand_time(rng), "time"); d.t("\n")
    if kind == "auto":
        d.t(f"Vehicle: {rng.randint(2012, 2026)} {rng.choice(['Subaru Outback', 'Honda Civic', 'Ford F-150', 'Toyota RAV4'])}  VIN "); d.v(vin(rng), "vehicle_identifier"); d.t("  Plate "); d.v(plate(rng), "license_plate")
        d.t("\nOther driver: "); o = Person(rng, P); d.v(o.full, "name"); d.t(", DL# "); d.v(dl_number(rng), "driver_license_number"); d.t(", insurer "); d.v(rng.choice(P.company), "company")
        d.t("\nDescription: rear-ended at the intersection of Main St and 4th Ave while stopped at a red light. Police report #" + str(rng.randint(10**5, 10**6)) + ".\n")
    elif kind == "home":
        d.t("Description: water damage from a burst supply line in the upstairs bathroom; contractor estimate attached.\nContractor: "); d.v(rng.choice(P.company), "company"); d.t("\n")
    else:
        d.t("Member ID: "); d.v(f"{rng.choice(['MBR', 'H'])}{rng.randint(10**7, 10**9)}", "health_plan_beneficiary_number"); d.t("\nProvider: "); dr = Person(rng, P); d.v(dr.full, "name"); d.t(f", {rng.choice(['urgent care', 'orthopedics', 'radiology'])}\nDescription: outpatient visit after a fall; X-ray and follow-up.\n")
    d.t(f"Estimated amount: ${money(rng, 400, 40000)}\nPay to: direct deposit, routing "); d.v(aba(rng), "bank_routing_number"); d.t(", account "); d.v(acct(rng), "account_number"); d.t("\n")
    return "insurance_claim", d

def gen_contract(rng, P):
    a, b = rng.sample(P.company, 2); sa, sb = Person(rng, P), Person(rng, P); d = Doc(); eff = rand_date(rng, 2025, 2026)
    kind = rng.choice(["MASTER SERVICES AGREEMENT", "PROMISSORY NOTE", "LOAN AGREEMENT", "CONSULTING AGREEMENT"])
    d.t(kind + "\n\nThis " + kind.title() + " (the \"Agreement\") is entered into as of "); d.v(fmt_date(eff, "long"), "date"); d.t(" by and between ")
    d.v(a, "company"); d.t(", a Delaware corporation with offices at "); put_address(d, Address(rng, P)); d.t(" (\"Company\"), and ")
    if rng.random() < 0.5: d.v(b, "company"); d.t(" (\"Counterparty\").\n\n")
    else: d.v(sb.full, "name"); d.t(", an individual residing at "); put_address(d, Address(rng, P)); d.t(" (\"Borrower\").\n\n")
    d.t(f"1. Principal. The Lender agrees to advance ${money(rng, 10000, 2000000, False)} at {rng.uniform(3, 12):.2f}% per annum, repayable in {rng.choice([12, 24, 36, 60])} monthly instalments.\n")
    d.t("2. Payments shall be made by wire to account "); d.v(acct(rng), "account_number"); d.t(" (ABA "); d.v(aba(rng), "bank_routing_number"); d.t(") or such other account as the Company designates in writing.\n")
    d.t("3. Notices. Notices to the Company shall be sent to the attention of "); d.v(sa.full, "name"); d.t(", "); d.v(rng.choice(["General Counsel", "Chief Financial Officer", "Treasurer"]), "occupation"); d.t(", at "); d.v(f"{slug(sa.first)}.{slug(sa.last)}@{company_domain(a, rng)}", "email"); d.t(".\n")
    d.t("4. Governing law. This Agreement is governed by the laws of the State of New York.\n\nIN WITNESS WHEREOF the parties have executed this Agreement.\n\nBy: ______________  Name: "); d.v(sa.full, "name"); d.t("  Date: "); d.v(fmt_date(eff, "us"), "date")
    d.t("\nBy: ______________  Name: "); d.v(sb.full, "name"); d.t("\n")
    return "contract", d

def gen_csv_export(rng, P):
    d = Doc(); kind = rng.choice(["customers", "payments", "cards"])
    if kind == "customers":
        d.t("customer_id,first_name,last_name,dob,email,phone,city,state,zip,risk_rating,opened\n")
        for _ in range(rng.randint(4, 9)):
            p = Person(rng, P); a = Address(rng, P)
            d.v(f"C{rng.randint(10**6, 10**7)}", "customer_id"); d.t(","); d.v(p.first, "first_name"); d.t(","); d.v(p.last, "last_name"); d.t(","); d.v(p.dob.isoformat(), "date_of_birth"); d.t(",")
            d.v(p.personal_email, "email"); d.t(","); d.v(p.phone.replace(",", ""), "phone_number"); d.t(","); d.v(a.city, "city"); d.t(","); d.v(a.state, "state"); d.t(","); d.v(a.zip, "postcode")
            d.t(f",{rng.choice(['LOW', 'MED', 'HIGH'])},"); d.v(fmt_date(rand_date(rng, 2015, 2026), "iso"), "date"); d.t("\n")
    elif kind == "payments":
        d.t("txn_id,value_date,payer_name,payer_iban,payee_name,payee_iban,amount,currency,status\n")
        for _ in range(rng.randint(4, 9)):
            p, q = Person(rng, P), Person(rng, P)
            d.t(f"T{rng.randint(10**8, 10**9)},"); d.v(fmt_date(rand_date(rng, 2026, 2026), "iso"), "date"); d.t(","); d.v(p.full, "name"); d.t(","); d.v(iban(rng, grouped=False), "iban"); d.t(",")
            if rng.random() < 0.3: d.v(rng.choice(P.company), "company")
            else: d.v(q.full, "name")
            d.t(","); d.v(iban(rng, grouped=False), "iban"); d.t(f",{rng.uniform(5, 20000):.2f},{rng.choice(['EUR', 'GBP'])},{rng.choice(['SETTLED', 'PENDING', 'RETURNED'])}\n")
    else:
        d.t("card_id|cardholder|pan|exp|cvv|billing_zip|last_txn_ip|status\n")
        for _ in range(rng.randint(4, 8)):
            p = Person(rng, P)
            d.t(f"K{rng.randint(10**5, 10**6)}|"); d.v(p.full, "name"); d.t("|"); d.v(card(rng, False), "credit_debit_card"); d.t(f"|{rng.randint(1, 12):02d}/{rng.randint(27, 31)}|"); d.v(f"{rng.randint(100, 999)}", "cvv")
            d.t("|"); d.v(rng.choice(P.city)[2], "postcode"); d.t("|"); d.v(ipv4(rng), "ipv4"); d.t(f"|{rng.choice(['ACTIVE', 'BLOCKED', 'EXPIRED'])}\n")
    return "csv_export", d

GENERATORS = [(gen_bank_statement, 16), (gen_loan_app, 15), (gen_kyc, 15), (gen_invoice, 15), (gen_mt103, 14), (gen_iso20022, 14), (gen_nacha, 12),
              (gen_brokerage, 14), (gen_trade_confirm, 12), (gen_w2, 13), (gen_1099, 13), (gen_claim, 15), (gen_contract, 12), (gen_csv_export, 20)]

def build(seed=SEED, split="dev", prefix="dev_finance_v2"):
    rng = random.Random(seed); P = Pools(split); rows = []
    plan = [g for g, n in GENERATORS for _ in range(n)]; rng.shuffle(plan)
    for i, g in enumerate(plan):
        doc_type, d = g(rng, P); text, spans = d.build()
        rows.append({"id": f"{prefix}_{i:04d}", "source": "synthetic_finance_v2", "domain": "finance",
                     "fmt": "unstructured" if doc_type in ("contract",) else "structured", "doc_type": doc_type, "text": text, "spans": spans})
    return rows

if __name__ == "__main__":
    out = os.path.join(ROOT, "data", "eval", "dev_finance_v2.jsonl"); rows = build()
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} docs -> {os.path.relpath(out, ROOT)}")
