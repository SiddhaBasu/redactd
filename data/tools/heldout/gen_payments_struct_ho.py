"""STRUCTURED-PAYMENTS pack (H4), HELD-OUT split. Lives only on claude/research-heldout. Never tune on it.

    python data/tools/heldout/gen_payments_struct_ho.py   -> data/eval/heldout_payments_struct.jsonl (200 docs)

Separate generator from the dev one: held-out value pools (odd-index half: people, companies, streets, cities, banks,
EU addresses), different message versions and layouts, and held-out-only templates (MT940 :86: in the Dutch
/TRTP/ style, FIX TradeCaptureReport and FIX 4.2 / FIXT headers, EDIFACT D.01B, a Box-style W-2, a UK/US payroll CSV
with different columns, Stripe-style customer JSON, a workers-API-style HR JSON, different remittance wording).

Formats: ISO 20022 pain.001 / pacs.008 / camt.053 / camt.054 XML, SWIFT MT103 / MT940, FIX ExecutionReport and
AllocationInstruction, NACHA files, UN/EDIFACT INVOIC and PAYMUL (NAD/CTA/COM/FII), W-2 and 1099 text, HR / finance
CSV and JSON exports. Every gold span has role "party" or "institution" (see synth_struct.py for the rule).
Field coverage follows research/data/field_dictionary.json.
"""
from __future__ import annotations
import datetime as dt, json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from synth_common import Person, Pools, Address, ROOT, rand_date, fmt_date, ssn, ein, aba, iban, acct, passport, us_phone, company_domain, money, TITLES
from synth_hard import Ident, nino, intl_phone
from synth_struct import RDoc, Bank, party_addr, CC_CCY, lei, gln, uetr, ref, isin

SEED = 4471209; SPLIT = "heldout"; PREFIX = "heldout_payments_struct"

def B(rng, P, cc=None): return Bank(rng, P, SPLIT, cc)
def ibcc(cc): return cc if cc in ("GB", "DE", "FR", "NL", "ES", "IE") else None
def iso_dt(rng): x = rand_date(rng, 2026, 2027); return f"{x.isoformat()}T{rng.randint(6, 21):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}", x
def iso_phone(rng): return f"+{rng.choice(['1', '44', '49', '33', '31'])}-{rng.randint(200, 999)}{rng.randint(1000000, 9999999)}"

# ---------------------------------------------------------------- ISO 20022 building blocks
def el(d, ind, tag, val, label=None, role=None):
    d.t(f"{'  ' * ind}<{tag}>")
    if label: d.v(val, label, role)
    else: d.t(val)
    d.t(f"</{tag}>\n")
def op(d, ind, tag, attrs=""): d.t(f"{'  ' * ind}<{tag}{attrs}>\n")
def cl(d, ind, tag): d.t(f"{'  ' * ind}</{tag}>\n")

def iso_addr(d, ind, a, style):
    op(d, ind, "PstlAdr")
    if style == "struct":
        el(d, ind + 1, "StrtNm", a.street, "street_address"); el(d, ind + 1, "BldgNb", a.bldg, "street_address"); el(d, ind + 1, "PstCd", a.pc, "postcode")
        el(d, ind + 1, "TwnNm", a.town, "city")
        if a.state: el(d, ind + 1, "CtrySubDvsn", a.state, "state")
    else:
        el(d, ind + 1, "AdrLine", a.line(), "street_address")
        d.t(f"{'  ' * (ind + 1)}<AdrLine>")
        if a.state: d.v(a.town, "city"); d.t(", "); d.v(a.state, "state"); d.t(" "); d.v(a.pc, "postcode")
        else: d.v(a.pc, "postcode"); d.t(" "); d.v(a.town, "city")
        d.t("</AdrLine>\n")
    el(d, ind + 1, "Ctry", a.cc); cl(d, ind, "PstlAdr")

def iso_party(d, ind, tag, rng, P, person=None, company=None, addr=True, ids=False, ctct=False):
    op(d, ind, tag)
    if person: el(d, ind + 1, "Nm", person.full, "name")
    else: el(d, ind + 1, "Nm", company, "company")
    if addr: iso_addr(d, ind + 1, party_addr(rng, P, SPLIT), rng.choice(["struct", "lines", "lines"]))
    if ids and person:
        op(d, ind + 1, "Id"); op(d, ind + 2, "PrvtId"); k = rng.random()
        if k < 0.5:
            op(d, ind + 3, "DtAndPlcOfBirth"); el(d, ind + 4, "BirthDt", person.dob.isoformat(), "date_of_birth")
            el(d, ind + 4, "CityOfBirth", rng.choice(P.city)[0], "city"); el(d, ind + 4, "CtryOfBirth", rng.choice(["US", "DE", "GB", "FR"])); cl(d, ind + 3, "DtAndPlcOfBirth")
        else:
            code, val, lab = rng.choice([("NIDN", None, "national_id"), ("CCPT", None, "passport_number"), ("CUST", None, "customer_id")])
            val = {"NIDN": f"{rng.choice('LMNPT')}{rng.randint(10**7, 10**8)}{rng.choice('CFGH')}", "CCPT": passport(rng), "CUST": f"C{rng.randint(10**6, 10**8)}"}[code]
            op(d, ind + 3, "Othr"); el(d, ind + 4, "Id", val, lab); d.t(f"{'  ' * (ind + 4)}<SchmeNm><Cd>{code}</Cd></SchmeNm>\n"); cl(d, ind + 3, "Othr")
        cl(d, ind + 2, "PrvtId"); cl(d, ind + 1, "Id")
    elif ids and company:
        d.t(f"{'  ' * (ind + 1)}<Id><OrgId><LEI>{lei(rng)}</LEI></OrgId></Id>\n")
    if ctct:
        c = person or Person(rng, P); op(d, ind + 1, "CtctDtls")
        if not person: el(d, ind + 2, "Nm", c.full, "name")
        if rng.random() < 0.6: el(d, ind + 2, "PhneNb", iso_phone(rng), "phone_number")
        el(d, ind + 2, "EmailAdr", c.personal_email if person else c.work_email or f"{c.first.lower()}.{c.last.lower()}@{company_domain(company, rng)}", "email"); cl(d, ind + 1, "CtctDtls")
    cl(d, ind, tag)

def iso_acct(d, ind, tag, rng, cc, holder=None):
    op(d, ind, tag); op(d, ind + 1, "Id")
    if cc in ("US",) or rng.random() < 0.1:
        op(d, ind + 2, "Othr"); el(d, ind + 3, "Id", acct(rng, 8, 14), "account_number"); cl(d, ind + 2, "Othr")
    else: el(d, ind + 2, "IBAN", iban(rng, cc if cc in ("GB", "DE", "FR", "NL", "ES", "IE") else None, grouped=False), "iban")
    cl(d, ind + 1, "Id")
    if rng.random() < 0.5: el(d, ind + 1, "Ccy", CC_CCY.get(cc, "EUR"))
    if holder and rng.random() < 0.3: el(d, ind + 1, "Nm", holder, "name")
    if rng.random() < 0.08:
        op(d, ind + 1, "Prxy"); d.t(f"{'  ' * (ind + 2)}<Tp><Cd>EMAL</Cd></Tp>\n"); el(d, ind + 2, "Id", Person(rng, P_GLOBAL[0]).personal_email, "email"); cl(d, ind + 1, "Prxy")
    cl(d, ind, tag)

def iso_agent(d, ind, tag, rng, bank, name=None, addr=None, clr=None):
    name = rng.random() < 0.45 if name is None else name; addr = (name and rng.random() < 0.6) if addr is None else addr
    clr = (bank.cc in ("US", "GB") and rng.random() < 0.4) if clr is None else clr
    with d.inst():
        op(d, ind, tag); op(d, ind + 1, "FinInstnId")
        if not clr or rng.random() < 0.5: el(d, ind + 2, "BICFI", bank.bic, "swift_bic")
        if clr:
            code, val = ("USABA", bank.aba) if bank.cc == "US" else ("GBDSC", bank.sort)
            d.t(f"{'  ' * (ind + 2)}<ClrSysMmbId><ClrSysId><Cd>{code}</Cd></ClrSysId><MmbId>"); d.v(val, "bank_routing_number"); d.t("</MmbId></ClrSysMmbId>\n")
        if rng.random() < 0.15: el(d, ind + 2, "LEI", lei(rng))
        if name: el(d, ind + 2, "Nm", bank.name, "company")
        if addr: iso_addr(d, ind + 2, bank.addr, rng.choice(["struct", "lines"]))
        cl(d, ind + 1, "FinInstnId")
        if rng.random() < 0.15: d.t(f"{'  ' * (ind + 1)}<BrnchId><Id>{rng.randint(100, 9999)}</Id></BrnchId>\n")
        cl(d, ind, tag)

def ustrd(d, ind, rng, P, about=None):
    d.t(f"{'  ' * ind}<RmtInf>\n{'  ' * (ind + 1)}<Ustrd>"); k = rng.random()
    if about and k < 0.35:
        d.t(rng.choice(["Payroll ", "Reimbursement ", "Security deposit ", "Allowance "])); about.mention(d, rng, ("upper", "full", "lastfirst")); d.t(rng.choice([" May", " wk 22", ""]))
    elif k < 0.5: d.t(f"Bill {rng.randint(1000, 99999)} ref {rng.randint(10**6, 10**7)}")
    else: d.t(rng.choice([f"OUR REF {ref(rng, '', 8)}", f"Lease L-{rng.randint(100, 999)} month {rng.randint(1, 12)}", f"/INV/{rng.randint(10**5, 10**6)}/{rng.randint(1, 9)}"]))
    d.t(f"</Ustrd>\n{'  ' * ind}</RmtInf>\n")

def iso_head(d, ns):
    d.t(f'<?xml version="1.0" encoding="UTF-8"?>\n<Document xmlns="urn:iso:std:iso:20022:tech:xsd:{ns}">\n')

def gen_pain001(rng, P):
    d = RDoc(); iso_head(d, f"pain.001.001.{rng.choice(['05', '11'])}"); d.t("  <CstmrCdtTrfInitn>\n"); n = rng.randint(1, 4)
    payer_co = rng.random() < 0.6; co = rng.choice(P.company); dp = None if payer_co else Person(rng, P)
    op(d, 2, "GrpHdr"); el(d, 3, "MsgId", ref(rng, "MSG", 12)); ts, x = iso_dt(rng); el(d, 3, "CreDtTm", ts, "date_time"); el(d, 3, "NbOfTxs", str(n))
    el(d, 3, "CtrlSum", f"{rng.uniform(100, 90000):.2f}"); iso_party(d, 3, "InitgPty", rng, P, person=dp, company=co if payer_co else None, addr=False, ids=payer_co and rng.random() < 0.5); cl(d, 2, "GrpHdr")
    op(d, 2, "PmtInf"); el(d, 3, "PmtInfId", ref(rng, "PMT", 10)); el(d, 3, "PmtMtd", "TRF"); el(d, 3, "NbOfTxs", str(n))
    d.t("      <PmtTpInf><SvcLvl><Cd>SEPA</Cd></SvcLvl></PmtTpInf>\n      <ReqdExctnDt><Dt>"); d.v((x + dt.timedelta(days=rng.randint(0, 3))).isoformat(), "date"); d.t("</Dt></ReqdExctnDt>\n")
    iso_party(d, 3, "Dbtr", rng, P, person=dp, company=co if payer_co else None, ids=not payer_co and rng.random() < 0.4, ctct=rng.random() < 0.3)
    dbank = B(rng, P); iso_acct(d, 3, "DbtrAcct", rng, dbank.cc, dp.full if dp else None); iso_agent(d, 3, "DbtrAgt", rng, dbank)
    for i in range(n):
        op(d, 3, "CdtTrfTxInf"); d.t(f"        <PmtId><InstrId>{ref(rng, 'I', 8)}</InstrId><EndToEndId>{ref(rng, 'E2E', 10)}</EndToEndId></PmtId>\n")
        d.t(f"        <Amt><InstdAmt Ccy=\"{CC_CCY.get(dbank.cc, 'EUR')}\">{rng.uniform(20, 25000):.2f}</InstdAmt></Amt>\n"); d.t(f"        <ChrgBr>{rng.choice(['SLEV', 'SHAR', 'DEBT'])}</ChrgBr>\n")
        cbank = B(rng, P); iso_agent(d, 4, "CdtrAgt", rng, cbank)
        cp = Person(rng, P) if (payer_co or rng.random() < 0.5) else None
        iso_party(d, 4, "Cdtr", rng, P, person=cp, company=None if cp else rng.choice(P.company), addr=rng.random() < 0.7, ids=rng.random() < 0.2)
        iso_acct(d, 4, "CdtrAcct", rng, cbank.cc, cp.full if cp else None)
        if rng.random() < 0.2: u = Person(rng, P); op(d, 4, "UltmtCdtr"); el(d, 5, "Nm", u.full, "name"); cl(d, 4, "UltmtCdtr")
        ustrd(d, 4, rng, P, Ident(cp, rng) if cp else None); cl(d, 3, "CdtTrfTxInf")
    cl(d, 2, "PmtInf"); d.t("  </CstmrCdtTrfInitn>\n</Document>\n")
    return "iso20022_pain001", d

def gen_pacs008(rng, P):
    d = RDoc(); iso_head(d, f"pacs.008.001.{rng.choice(['07', '10'])}"); d.t("  <FIToFICstmrCdtTrf>\n"); ia, ib = B(rng, P), B(rng, P)
    op(d, 2, "GrpHdr"); el(d, 3, "MsgId", ref(rng, "", 16)); ts, x = iso_dt(rng); el(d, 3, "CreDtTm", ts, "date_time"); el(d, 3, "NbOfTxs", "1")
    d.t(f"      <SttlmInf><SttlmMtd>{rng.choice(['INDA', 'INGA', 'CLRG'])}</SttlmMtd></SttlmInf>\n")
    if rng.random() < 0.5: iso_agent(d, 3, "InstgAgt", rng, ia, name=False, clr=False); iso_agent(d, 3, "InstdAgt", rng, ib, name=False, clr=False)
    cl(d, 2, "GrpHdr"); op(d, 2, "CdtTrfTxInf")
    d.t(f"      <PmtId><InstrId>{ref(rng, '', 12)}</InstrId><EndToEndId>{ref(rng, 'E2E', 10)}</EndToEndId><UETR>{uetr(rng)}</UETR></PmtId>\n")
    d.t(f"      <IntrBkSttlmAmt Ccy=\"{rng.choice(['EUR', 'USD', 'GBP'])}\">{rng.uniform(100, 500000):.2f}</IntrBkSttlmAmt>\n      <IntrBkSttlmDt>"); d.v(x.isoformat(), "date"); d.t("</IntrBkSttlmDt>\n")
    d.t(f"      <ChrgBr>{rng.choice(['SHAR', 'DEBT', 'CRED'])}</ChrgBr>\n")
    if rng.random() < 0.5: iso_agent(d, 3, "IntrmyAgt1", rng, B(rng, P), name=rng.random() < 0.7)
    dp = Person(rng, P) if rng.random() < 0.65 else None
    iso_party(d, 3, "Dbtr", rng, P, person=dp, company=None if dp else rng.choice(P.company), ids=rng.random() < 0.5, ctct=rng.random() < 0.15)
    dbank = B(rng, P); iso_acct(d, 3, "DbtrAcct", rng, dbank.cc); iso_agent(d, 3, "DbtrAgt", rng, dbank)
    cbank = B(rng, P); iso_agent(d, 3, "CdtrAgt", rng, cbank); cp = Person(rng, P) if rng.random() < 0.6 else None
    iso_party(d, 3, "Cdtr", rng, P, person=cp, company=None if cp else rng.choice(P.company), ids=rng.random() < 0.2)
    iso_acct(d, 3, "CdtrAcct", rng, cbank.cc)
    if rng.random() < 0.25: u = Person(rng, P); op(d, 3, "UltmtDbtr"); el(d, 4, "Nm", u.full, "name"); cl(d, 3, "UltmtDbtr")
    if rng.random() < 0.3: d.t(f"      <Purp><Cd>{rng.choice(['SALA', 'SUPP', 'TAXS', 'GDDS'])}</Cd></Purp>\n")
    if rng.random() < 0.5: ustrd(d, 3, rng, P, Ident(cp, rng) if cp else None)
    else: d.t(f"      <RmtInf><Strd><CdtrRefInf><Tp><CdOrPrtry><Cd>SCOR</Cd></CdOrPrtry></Tp><Ref>RF{rng.randint(10, 99)}{ref(rng, '', 12)}</Ref></CdtrRefInf></Strd></RmtInf>\n")
    cl(d, 2, "CdtTrfTxInf"); d.t("  </FIToFICstmrCdtTrf>\n</Document>\n")
    return "iso20022_pacs008", d

def camt_entry(d, ind, rng, P, x, acc_cc):
    op(d, ind, "Ntry"); cd = rng.choice(["CRDT", "DBIT"]); d.t(f"{'  ' * (ind + 1)}<Amt Ccy=\"{CC_CCY.get(acc_cc, 'EUR')}\">{rng.uniform(5, 9000):.2f}</Amt>\n{'  ' * (ind + 1)}<CdtDbtInd>{cd}</CdtDbtInd>\n")
    d.t(f"{'  ' * (ind + 1)}<Sts><Cd>BOOK</Cd></Sts>\n{'  ' * (ind + 1)}<BookgDt><Dt>"); d.v(x.isoformat(), "date"); d.t(f"</Dt></BookgDt>\n{'  ' * (ind + 1)}<ValDt><Dt>")
    d.v((x + dt.timedelta(days=rng.choice([0, 0, 1]))).isoformat(), "date"); d.t(f"</Dt></ValDt>\n{'  ' * (ind + 1)}<AcctSvcrRef>{ref(rng, '', 14)}</AcctSvcrRef>\n")
    d.t(f"{'  ' * (ind + 1)}<BkTxCd><Domn><Cd>PMNT</Cd><Fmly><Cd>{rng.choice(['RCDT', 'ICDT', 'RDDT'])}</Cd><SubFmlyCd>{rng.choice(['ESCT', 'DMCT', 'AUTT'])}</SubFmlyCd></Fmly></Domn></BkTxCd>\n")
    i2 = ind + 1; op(d, i2, "NtryDtls"); op(d, i2 + 1, "TxDtls"); d.t(f"{'  ' * (i2 + 2)}<Refs><EndToEndId>{ref(rng, 'E2E', 10)}</EndToEndId></Refs>\n")
    cp = Person(rng, P) if rng.random() < 0.65 else None; side = "Dbtr" if cd == "CRDT" else "Cdtr"
    op(d, i2 + 2, "RltdPties"); op(d, i2 + 3, side)
    if rng.random() < 0.5: op(d, i2 + 4, "Pty"); (el(d, i2 + 5, "Nm", cp.full, "name") if cp else el(d, i2 + 5, "Nm", rng.choice(P.company), "company")); cl(d, i2 + 4, "Pty")
    else: (el(d, i2 + 4, "Nm", cp.full, "name") if cp else el(d, i2 + 4, "Nm", rng.choice(P.company), "company"))
    cl(d, i2 + 3, side); bank = B(rng, P); iso_acct(d, i2 + 3, side + "Acct", rng, bank.cc); cl(d, i2 + 2, "RltdPties")
    if rng.random() < 0.6: op(d, i2 + 2, "RltdAgts"); iso_agent(d, i2 + 3, side + "Agt", rng, bank, name=rng.random() < 0.3, addr=False); cl(d, i2 + 2, "RltdAgts")
    if rng.random() < 0.6: ustrd(d, i2 + 2, rng, P, Ident(cp, rng) if cp else None)
    cl(d, i2 + 1, "TxDtls"); cl(d, i2, "NtryDtls")
    if rng.random() < 0.5:
        d.t(f"{'  ' * (ind + 1)}<AddtlNtryInf>{rng.choice(['SEPA-LASTSCHRIFT VON ', 'PAYMENT RECEIVED ', 'OVERBOEKING ', 'VIREMENT DE '])}")
        if cp: Ident(cp, rng).mention(d, rng, ("upper", "lastfirst"))
        else: d.v(rng.choice(P.company).upper(), "company")
        d.t("</AddtlNtryInf>\n")
    cl(d, ind, "Ntry")

def gen_camt(rng, P, which):
    d = RDoc(); root, blk = {"053": ("BkToCstmrStmt", "Stmt"), "054": ("BkToCstmrDbtCdtNtfctn", "Ntfctn")}[which]
    iso_head(d, f"camt.{which}.001.{rng.choice(['04', '10'])}"); d.t(f"  <{root}>\n")
    op(d, 2, "GrpHdr"); el(d, 3, "MsgId", ref(rng, "", 14)); ts, x = iso_dt(rng); el(d, 3, "CreDtTm", ts, "date_time"); cl(d, 2, "GrpHdr")
    op(d, 2, blk); el(d, 3, "Id", ref(rng, "", 12))
    if which == "053": el(d, 3, "ElctrncSeqNb", str(rng.randint(1, 300)))
    el(d, 3, "CreDtTm", ts, "date_time"); bank = B(rng, P)
    owner = Person(rng, P) if rng.random() < 0.6 else None
    op(d, 3, "Acct")
    op(d, 4, "Id")
    if bank.cc == "US": op(d, 5, "Othr"); el(d, 6, "Id", acct(rng, 9, 12), "account_number"); cl(d, 5, "Othr")
    else: el(d, 5, "IBAN", iban(rng, ibcc(bank.cc), grouped=False), "iban")
    cl(d, 4, "Id"); el(d, 4, "Ccy", CC_CCY[bank.cc])
    iso_party(d, 4, "Ownr", rng, P, person=owner, company=None if owner else rng.choice(P.company), addr=rng.random() < 0.7)
    iso_agent(d, 4, "Svcr", rng, bank, name=rng.random() < 0.6); cl(d, 3, "Acct")
    if which == "053":
        for tp in ("OPBD", "CLBD"):
            d.t(f"      <Bal><Tp><CdOrPrtry><Cd>{tp}</Cd></CdOrPrtry></Tp><Amt Ccy=\"{CC_CCY[bank.cc]}\">{rng.uniform(100, 90000):.2f}</Amt><CdtDbtInd>CRDT</CdtDbtInd><Dt><Dt>")
            d.v(x.isoformat(), "date"); d.t("</Dt></Dt></Bal>\n")
    for _ in range(rng.randint(1, 4) if which == "053" else rng.randint(1, 2)):
        x -= dt.timedelta(days=rng.randint(0, 3)); camt_entry(d, 3, rng, P, x, bank.cc)
    cl(d, 2, blk); d.t(f"  </{root}>\n</Document>\n")
    return f"iso20022_camt{which}", d

def gen_camt053(rng, P): return gen_camt(rng, P, "053")
def gen_camt054(rng, P): return gen_camt(rng, P, "054")

# ---------------------------------------------------------------- SWIFT MT
def mt_head(d, rng, s, r, mt, out=False):
    d.t("{1:F01"); d.I(s.bic8 + "A" + (s.bic[8:] or "XXX"), "swift_bic"); d.t(f"{rng.randint(1000, 9999)}{rng.randint(100000, 999999)}}}{{2:{'O' if out else 'I'}{mt}")
    if out: d.t(f"{rng.randint(1000, 2359):04d}{rng.randint(260101, 261231)}")
    d.I(r.bic8 + "X" + (r.bic[8:] or "XXX"), "swift_bic"); d.t("N}")
    if not out: d.t(f"{{3:{{108:{ref(rng, '', 12)}}}{{121:{uetr(rng)}}}}}")
    d.t("{4:\n")

def mt_bank_d(d, rng, tag, bank):
    with d.inst():
        d.t(f":{tag}D:")
        if bank.cc == "US": d.t("//FW"); d.v(bank.aba, "bank_routing_number"); d.t("\n")
        elif bank.cc == "GB": d.t("//SC"); d.v(bank.sort, "bank_routing_number"); d.t("\n")
        d.v(bank.name.upper(), "company"); d.t("\n"); d.v(bank.addr.line().upper(), "street_address"); d.t("\n"); d.v(bank.addr.town.upper(), "city"); d.t("\n")

def gen_mt103(rng, P):
    d = RDoc(); s, r = B(rng, P), B(rng, P); mt_head(d, rng, s, r, "103"); vd = rand_date(rng, 2026, 2027); ccy = rng.choice(["USD", "EUR", "GBP"])
    d.t(f":20:{ref(rng, rng.choice(['FT', 'TRF', '']), 10)}\n:23B:CRED\n:32A:"); d.v(vd.strftime("%y%m%d"), "date"); amt = f"{rng.uniform(500, 250000):.2f}".replace(".", ",")
    d.t(f"{ccy}{amt}\n")
    if rng.random() < 0.4: d.t(f":33B:{ccy}{amt}\n")
    a = Person(rng, P); aa = party_addr(rng, P, SPLIT); fmt = rng.choice(["K", "K", "F"])
    d.t(f":50{fmt}:/")
    d.v(iban(rng, grouped=False) if aa.cc != "US" else acct(rng, 8, 14), "iban" if aa.cc != "US" else "account_number"); d.t("\n")
    if fmt == "K":
        d.v(a.full.upper(), "name"); d.t("\n"); d.v(aa.line().upper(), "street_address"); d.t("\n")
        if aa.state: d.v(aa.town.upper(), "city"); d.t(" "); d.v(aa.state, "state"); d.t(" "); d.v(aa.pc, "postcode")
        else: d.v(aa.pc, "postcode"); d.t(" "); d.v(aa.town.upper(), "city")
        d.t("\n")
    else:
        d.t("1/"); d.v(a.full.upper(), "name"); d.t("\n2/"); d.v(aa.line().upper(), "street_address"); d.t(f"\n3/{aa.cc}/"); d.v(aa.town.upper(), "city"); d.t("\n")
        if rng.random() < 0.6: d.t("4/"); d.v(a.dob.strftime("%Y%m%d"), "date_of_birth"); d.t("\n")
        if rng.random() < 0.4: d.t(f"6/{aa.cc}/{rng.choice(['BANK', 'CUST'])}/"); d.v(f"{rng.randint(10**6, 10**9)}", "customer_id"); d.t("\n")
        if rng.random() < 0.4: d.t(f"7/{aa.cc}/"); d.v(f"{rng.choice('LMNPT')}{rng.randint(10**7, 10**8)}", "national_id"); d.t("\n")
    if rng.random() < 0.6: d.t(":52A:"); d.I(s.bic, "swift_bic"); d.t("\n")
    else: mt_bank_d(d, rng, "52", s)
    if rng.random() < 0.35: d.t(":53B:/"); d.I(acct(rng, 8, 12), "account_number"); d.t("\n")
    if rng.random() < 0.3: d.t(":56A:"); d.I(B(rng, P).bic, "swift_bic"); d.t("\n")
    if rng.random() < 0.6: d.t(":57A:"); d.I(r.bic, "swift_bic"); d.t("\n")
    else: mt_bank_d(d, rng, "57", r)
    b = Person(rng, P); ba = party_addr(rng, P, SPLIT); bco = rng.random() < 0.3
    d.t(f":59{'F' if rng.random() < 0.3 and not bco else ''}:/")
    if ba.cc != "US": d.v(iban(rng, ba.cc if ba.cc in ("GB", "DE", "FR", "NL", "ES", "IE") else None, grouped=False), "iban")
    else: d.v(acct(rng, 8, 14), "account_number")
    d.t("\n")
    if bco: d.v(rng.choice(P.company).upper(), "company"); d.t("\n")
    else: d.v(b.full.upper(), "name"); d.t("\n")
    d.v(ba.line().upper(), "street_address"); d.t("\n"); d.v(ba.town.upper(), "city"); d.t("\n")
    k = rng.random(); d.t(":70:")
    if k < 0.35 and not bco: d.t(f"/RFB/{rng.choice(['SCHOOL FEES', 'DEPOSIT', 'FAMILY SUPPORT', 'MORTGAGE'])} "); Ident(b, rng).mention(d, rng, ("upper", "initlast")); d.t("\n")
    else: d.t(f"/INV/{rng.randint(2026000, 2026999)} {rng.choice(['MAINTENANCE', 'LICENCE FEE', 'FREIGHT'])}\n")
    d.t(f":71A:{rng.choice(['SHA', 'OUR', 'BEN'])}\n")
    if rng.random() < 0.3:
        d.t(":72:")
        if rng.random() < 0.5: d.t("/INS/"); d.I(B(rng, P).bic, "swift_bic"); d.t("\n")
        else: c = Person(rng, P); d.t("/REC/ATTN "); d.v(c.full.upper(), "name"); d.t("\n//TEL "); d.v(us_phone(rng), "phone_number"); d.t("\n")
    d.t("-}")
    return "swift_mt103", d

def gen_mt940(rng, P):
    d = RDoc(); s = B(rng, P); r = B(rng, P); mt_head(d, rng, s, r, "940", out=True); x = rand_date(rng, 2026, 2027); ccy = CC_CCY[s.cc]
    d.t(f":20:{ref(rng, '940', 9)}\n:21:NONREF\n:25:")
    if rng.random() < 0.4: d.I(s.bic8, "swift_bic"); d.t("/"); d.v(acct(rng, 8, 12), "account_number")
    else: d.v(iban(rng, ibcc(s.cc), grouped=False), "iban")
    bal = rng.uniform(1000, 60000); d.t(f"\n:28C:{rng.randint(1, 365)}/1\n:60F:D"); d.v(x.strftime("%y%m%d"), "date"); d.t(f"{ccy}{bal:.2f}".replace(".", ",") + "\n")
    for _ in range(rng.randint(2, 6)):
        x += dt.timedelta(days=rng.randint(0, 3)); cd = rng.choice(["C", "D", "RC"]); amt = rng.uniform(5, 4000)
        d.t(":61:"); d.v(x.strftime("%y%m%d"), "date"); d.t(f"{cd}{amt:.2f}".replace(".", ",") + f"N{rng.choice(['TRF', 'DDT', 'COM', 'CHK'])}{ref(rng, '', 8)}\n:86:")
        p = Person(rng, P); k = rng.random()
        if k < 0.5:
            d.t(f"/TRTP/{rng.choice(['SEPA OVERBOEKING', 'SEPA INCASSO ALGEMEEN DOORLOPEND', 'IDEAL'])}/IBAN/"); d.v(iban(rng, "NL", grouped=False), "iban"); d.t("/BIC/"); d.I(B(rng, P).bic, "swift_bic")
            d.t("/NAME/"); d.v(p.full.upper(), "name"); d.t(f"/REMI/{rng.choice(['HUUR', 'FACTUUR', 'CONTRIBUTIE'])} {rng.randint(100, 9999)}/EREF/{ref(rng, '', 10)}")
        elif k < 0.75:
            d.t(f"{rng.choice(['051', '082'])}?00{rng.choice(['DAUERAUFTRAG', 'GEHALT/RENTE'])}?20{rng.choice(['Lohn', 'Miete'])} {rng.randint(1, 12)}/{x.year}?32"); d.v(p.full.upper()[:27].strip(), "name")
        else:
            d.t(rng.choice(["INCOMING WIRE ", "BILL PAY ", "MOBILE DEPOSIT REF "]))
            if rng.random() < 0.6: Ident(p, rng).mention(d, rng, ("upper", "lastfirst"))
            else: d.v(rng.choice(P.company).upper(), "company")
        d.t("\n"); bal += amt if "C" in cd else -amt
    d.t(":62F:C"); d.v(x.strftime("%y%m%d"), "date"); d.t(f"{ccy}{abs(bal):.2f}".replace(".", ",") + "\n:64:C"); d.v(x.strftime("%y%m%d"), "date"); d.t(f"{ccy}{abs(bal):.2f}".replace(".", ",") + "\n-}")
    return "swift_mt940", d

# ---------------------------------------------------------------- FIX
def fix_ts(rng, x): return f"{x.strftime('%Y%m%d')}-{rng.randint(13, 21):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}.{rng.randint(0, 999):03d}"
def trader_id(p, rng): return rng.choice([p.first[0] + p.last, p.first[:2] + p.last[:4], f"{p.first[0]}{p.last}{rng.randint(1, 9)}"]).upper()

def fix_parties(d, rng, P, sep, firm, kinds):
    d.t(f"453={len(kinds)}{sep}")
    for k in kinds:
        if k == "exec_bic": d.t("448="); d.I(firm.bic, "swift_bic"); d.t(f"{sep}447=B{sep}452=1{sep}")
        elif k == "clear_lei": d.t(f"448={lei(rng)}{sep}447=N{sep}452=4{sep}")
        elif k == "clear_bic": d.t("448="); d.I(B(rng, P).bic, "swift_bic"); d.t(f"{sep}447=B{sep}452=4{sep}")
        elif k == "client": d.t("448="); d.v(f"CL{rng.randint(10**5, 10**7)}", "customer_id"); d.t(f"{sep}447=D{sep}452=3{sep}")
        elif k == "client_tax": d.t("448="); d.v(ssn(rng), "ssn"); d.t(f"{sep}447=J{sep}452=3{sep}")
        elif k == "cust_acct": d.t("448="); d.v(acct(rng, 7, 10), "account_number"); d.t(f"{sep}447=D{sep}452=24{sep}")
        elif k == "trader":
            p = Person(rng, P); d.t("448="); d.v(trader_id(p, rng), "user_name"); d.t(f"{sep}447=D{sep}452={rng.choice(['11', '12', '36'])}{sep}")
            subs = rng.sample(["9", "8", "7"], rng.randint(0, 3)); d.t(f"802={len(subs)}{sep}") if subs else None
            for st in subs:
                d.t("523=")
                if st == "9": d.v(p.full, "name")
                elif st == "8": d.v(f"{p.first.lower()}.{p.last.lower()}@{company_domain(firm.name, rng)}", "email")
                else: d.v(f"+1 {rng.randint(201, 989)} {rng.randint(201, 989)} {rng.randint(1000, 9999)}", "phone_number")
                d.t(f"{sep}803={st}{sep}")

def fix_head(d, rng, sep, mt, x, P):
    d.t(f"8={rng.choice(['FIX.4.2', 'FIXT.1.1'])}{sep}9={rng.randint(180, 700)}{sep}35={mt}{sep}49={ref(rng, '', 6)}{sep}56={ref(rng, '', 6)}{sep}34={rng.randint(1, 99999)}{sep}52="); d.v(fix_ts(rng, x), "date_time"); d.t(sep)
    if rng.random() < 0.5: d.t("50="); d.v(trader_id(Person(rng, P), rng), "user_name"); d.t(sep)
    if rng.random() < 0.3: d.t("116="); d.v(trader_id(Person(rng, P), rng), "user_name"); d.t(sep)

def gen_fix_exec(rng, P):
    d = RDoc(); sep = rng.choice(["|", "|", "\x01", "^A"]); x = rand_date(rng, 2026, 2027); firm = B(rng, P); out = []
    for _ in range(rng.randint(1, 3)):
        fix_head(d, rng, sep, "8", x, P); q = rng.randint(1, 50) * 100; px = rng.uniform(5, 900)
        d.t(f"37={ref(rng, 'O', 9)}{sep}11={ref(rng, 'C', 9)}{sep}17={ref(rng, 'X', 9)}{sep}150=F{sep}39=2{sep}1=")
        d.v(f"{rng.randint(100, 999)}-{rng.randint(10000, 99999)}", "account_number"); d.t(f"{sep}55={rng.choice(['ACME', 'XYZQ', 'KLMN', 'BRVO'])}{sep}48={isin(rng)}{sep}22=4{sep}54={rng.choice('12')}{sep}38={q}{sep}32={q}{sep}31={px:.4f}{sep}6={px:.4f}{sep}")
        d.t("60="); d.v(fix_ts(rng, x), "date_time"); d.t(f"{sep}75="); d.v(x.strftime("%Y%m%d"), "date"); d.t(f"{sep}64="); d.v((x + dt.timedelta(days=1)).strftime("%Y%m%d"), "date"); d.t(sep)
        fix_parties(d, rng, P, sep, firm, rng.sample(["exec_bic", "clear_lei", "clear_bic", "client", "client_tax", "cust_acct", "trader"], rng.randint(2, 5)))
        if rng.random() < 0.3: c = Person(rng, P); d.t("58=per call with "); Ident(c, rng).mention(d, rng, ("first", "full")); d.t(sep)
        d.t(f"10={rng.randint(0, 255):03d}{sep}\n")
    return "fix_execution_report", d

def gen_fix_alloc(rng, P):
    d = RDoc(); sep = rng.choice(["|", "\x01", "^A"]); x = rand_date(rng, 2026, 2027); firm = B(rng, P)
    fix_head(d, rng, sep, "J", x, P); n = rng.randint(2, 5); q = rng.randint(10, 200) * 100
    d.t(f"70={ref(rng, 'A', 9)}{sep}71=0{sep}626=2{sep}857=1{sep}54={rng.choice('12')}{sep}55={rng.choice(['QRST', 'MNOP'])}{sep}48={isin(rng)}{sep}22=4{sep}53={q}{sep}6={rng.uniform(5, 900):.4f}{sep}75=")
    d.v(x.strftime("%Y%m%d"), "date"); d.t(f"{sep}64="); d.v((x + dt.timedelta(days=rng.choice([1, 2]))).strftime("%Y%m%d"), "date"); d.t(sep)
    fix_parties(d, rng, P, sep, firm, rng.sample(["exec_bic", "clear_bic", "trader", "client"], rng.randint(1, 3)))
    d.t(f"78={n}{sep}")
    for _ in range(n):
        d.t("79="); d.v(rng.choice([acct(rng, 6, 9), f"{rng.choice('ABKZ')}{rng.randint(10**6, 10**7)}"]), "account_number"); d.t(f"{sep}80={q // n}{sep}")
        if rng.random() < 0.4: d.t("161=for benefit of "); d.v(Person(rng, P).full, "name"); d.t(sep)
        if rng.random() < 0.3: d.t(f"539=1{sep}524="); d.v(f"BO{rng.randint(10**5, 10**7)}", "customer_id"); d.t(f"{sep}525=D{sep}538=3{sep}")
    d.t(f"10={rng.randint(0, 255):03d}{sep}\n")
    return "fix_allocation", d

def gen_fix_tcr(rng, P):
    d = RDoc(); sep = rng.choice(["|", "\x01"]); x = rand_date(rng, 2026, 2027); firm = B(rng, P)
    fix_head(d, rng, sep, "AE", x, P); q = rng.randint(1, 90) * 100; px = rng.uniform(5, 900)
    d.t(f"571={ref(rng, 'TR', 9)}{sep}487=0{sep}570=N{sep}55={rng.choice(['QRST', 'MNOP', 'WXYZ'])}{sep}48={isin(rng)}{sep}22=4{sep}32={q}{sep}31={px:.4f}{sep}75="); d.v(x.strftime("%Y%m%d"), "date")
    d.t(f"{sep}60="); d.v(fix_ts(rng, x), "date_time"); d.t(f"{sep}552={rng.choice([1, 2])}{sep}")
    for side in rng.sample(["1", "2"], rng.choice([1, 2])):
        d.t(f"54={side}{sep}37={ref(rng, 'O', 9)}{sep}1="); d.v(f"{rng.randint(10, 99)}{rng.randint(100000, 999999)}", "account_number"); d.t(sep)
        fix_parties(d, rng, P, sep, firm, rng.sample(["exec_bic", "clear_lei", "client", "client_tax", "trader", "cust_acct"], rng.randint(2, 4)))
    if rng.random() < 0.3: d.t("58=confirmed by "); Ident(Person(rng, P), rng).mention(d, rng, ("full", "initlast")); d.t(sep)
    d.t(f"10={rng.randint(0, 255):03d}{sep}\n")
    return "fix_trade_capture", d

# ---------------------------------------------------------------- NACHA
def gen_nacha(rng, P):
    d = RDoc(); co = rng.choice(P.company); odfi = B(rng, P, "US"); dest = B(rng, P, "US"); now = rand_date(rng, 2026, 2027)
    def field(val, width, label=None, role=None, right=False):
        val = val[:width].strip(); pad = " " * (width - len(val))
        if right: d.t(pad); d.v(val, label, role)
        else: d.v(val, label, role); d.t(pad)
    d.t("101 "); field(dest.aba, 9, "bank_routing_number", "institution"); d.t(" "); field(odfi.aba, 9, "bank_routing_number", "institution")
    d.t(now.strftime("%y%m%d") + f"{rng.randint(0, 2359):04d}A094101"); field(dest.name.upper(), 23, "company", "institution"); field(co.upper(), 23, "company", "institution"); d.t(" " * 8 + "\n")
    eid = ein(rng).replace("-", ""); sec = rng.choice(["PPD", "PPD", "CCD"]); desc = {"PPD": rng.choice(["SALARY", "TRAVEL EXP", "ANNUITY"]), "CCD": "VENDOR PAY"}[sec]
    d.t("5200"); field(co.upper(), 16, "company", "institution"); d.t(" " * 20 + "1"); d.I(eid, "tax_id"); d.t(f"{sec}{desc:<10}"); eff = now + dt.timedelta(days=rng.randint(1, 3))
    d.t(now.strftime("%b%d").upper()[:6].ljust(6)); d.v(eff.strftime("%y%m%d"), "date"); d.t("   1" + odfi.aba[:8] + "0000001\n")
    for i in range(rng.randint(2, 7)):
        p = Person(rng, P); rd = B(rng, P, "US"); add = rng.random() < 0.25
        d.t(f"6{rng.choice(['22', '32'])}"); d.I(rd.aba, "bank_routing_number"); field(acct(rng, 6, 14), 17, "account_number"); d.t(f"{rng.randint(1000, 999999):010d}")
        if sec == "CCD": field(f"V{rng.randint(10000, 99999)}", 15); field(rng.choice(P.company).upper(), 22, "company")
        else: field(p.emp_id, 15, "employee_id"); field(p.full.upper(), 22, "name")
        d.t(f"  {1 if add else 0}" + odfi.aba[:8] + f"{i + 1:07d}\n")
        if add:
            d.t("705"); k = rng.random()
            if k < 0.5: info = f"DSS*{rng.randint(10**5, 10**6)}*ALIMONY FOR "; d.t(info); nm = Person(rng, P).full.upper(); d.v(nm, "name"); d.t(" " * (80 - len(info) - len(nm)))
            else: d.t(f"INV {rng.randint(1000, 9999)} {rng.randint(1000, 9999)} RMR*IV*{rng.randint(10**5, 10**6)}".ljust(80))
            d.t(f"0001{i + 1:07d}\n")
    d.t("8200" + "0" * 6 + " " * 60 + odfi.aba[:8] + "0000001\n9000001000001" + "0" * 30 + " " * 39 + "\n")
    return "nacha_ach", d

# ---------------------------------------------------------------- EDIFACT
def edi_nad(d, rng, P, q, name, lab, a=None):
    a = a or party_addr(rng, P, SPLIT); d.t(f"NAD+{q}+" + (f"{gln(rng)}::9" if q in ("BY", "SU", "IV") else "") + "++"); d.v(name.upper(), lab); d.t("+"); d.v(a.line().upper(), "street_address"); d.t("+"); d.v(a.town.upper(), "city"); d.t("+")
    if a.state: d.v(a.state, "state")
    d.t("+"); d.v(a.pc, "postcode"); d.t(f"+{a.cc}'\n")

def edi_fii(d, rng, P, q, holder, hlab, bank):
    d.t(f"FII+{q}+")
    if bank.cc == "US": d.v(acct(rng, 8, 14), "account_number")
    else: d.v(iban(rng, ibcc(bank.cc), grouped=False), "iban")
    d.t(":"); d.v(holder.upper(), hlab); d.t("+")
    with d.inst():
        if bank.cc == "US": d.t(":::"); d.v(bank.aba, "bank_routing_number"); d.t(":19:5:")
        else: d.v(bank.bic, "swift_bic"); d.t(":25:5::::")
        d.v(bank.name.upper(), "company"); d.t(":"); d.v(bank.addr.town.upper(), "city")
    d.t("'\n")

def edi_head(d, rng, msg, x):
    nl = rng.choice(["\n", "\n", ""]); d.t("UNA:+.? '" + nl + f"UNB+UNOA:4+{gln(rng)}:14+{gln(rng)}:14+{x.strftime('%y%m%d')}:{rng.randint(0, 23):02d}{rng.randint(0, 59):02d}+{ref(rng, '', 8)}'\n")
    d.t(f"UNH+1+{msg}:D:01B:UN" + (":EAN010" if msg == "INVOIC" else "") + "'\n")

def gen_edi_invoic(rng, P):
    d = RDoc(); x = rand_date(rng, 2026, 2027); edi_head(d, rng, "INVOIC", x); su, by = rng.choice(P.company), rng.choice(P.company)
    d.t(f"BGM+380+{ref(rng, 'INV', 7)}+9'\nDTM+137:"); d.v(x.strftime("%Y%m%d"), "date"); d.t(":102'\n")
    edi_nad(d, rng, P, "SU", su, "company"); edi_nad(d, rng, P, "BY", by, "company")
    if rng.random() < 0.8:
        c = Person(rng, P); d.t(f"CTA+{rng.choice(['IC', 'PD', 'AD'])}+{rng.choice(['PURCH', 'AP', 'D' + str(rng.randint(10, 99))])}:"); d.v(c.full.upper(), "name"); d.t("'\n")
        if rng.random() < 0.8: d.t("COM+"); d.v(intl_phone(rng).replace(" ", ""), "phone_number"); d.t(":TE'\n")
        if rng.random() < 0.7: d.t("COM+"); d.v(f"{c.first.lower()}.{c.last.lower()}@{company_domain(by, rng)}", "email"); d.t(":EM'\n")
    if rng.random() < 0.35: edi_nad(d, rng, P, "DP", Person(rng, P).full, "name")
    edi_fii(d, rng, P, "RB", su, "company", B(rng, P))
    for i in range(rng.randint(1, 4)):
        d.t(f"LIN+{i + 1}++{rng.randint(10**12, 10**13)}:EN'\nQTY+47:{rng.randint(1, 500)}'\nMOA+203:{rng.uniform(10, 9000):.2f}'\nPRI+AAA:{rng.uniform(1, 90):.2f}'\n")
    d.t(f"UNS+S'\nMOA+77:{rng.uniform(100, 90000):.2f}'\nUNT+{rng.randint(15, 40)}+1'\nUNZ+1+{ref(rng, '', 8)}'")
    return "edifact_invoic", d

def gen_edi_paymul(rng, P):
    d = RDoc(); x = rand_date(rng, 2026, 2027); edi_head(d, rng, "PAYMUL", x); orderer_co = rng.random() < 0.6
    d.t(f"BGM+452+{ref(rng, 'PM', 8)}+9'\nDTM+137:"); d.v(x.strftime("%Y%m%d"), "date"); d.t(":102'\nLIN+1'\nDTM+203:"); d.v((x + dt.timedelta(days=1)).strftime("%Y%m%d"), "date"); d.t(":102'\n")
    d.t(f"RFF+AEK:{ref(rng, '', 10)}'\nMOA+9:{rng.uniform(100, 90000):.2f}:{rng.choice(['EUR', 'USD', 'GBP'])}'\n")
    on = rng.choice(P.company) if orderer_co else Person(rng, P).full; olab = "company" if orderer_co else "name"
    edi_fii(d, rng, P, "OR", on, olab, B(rng, P)); edi_nad(d, rng, P, "OY", on, olab)
    for k in range(rng.randint(1, 3)):
        bp = Person(rng, P); d.t(f"SEQ++{k + 1}'\nMOA+9:{rng.uniform(20, 9000):.2f}'\nRFF+CR:{ref(rng, '', 10)}'\n")
        edi_fii(d, rng, P, "BF", bp.full, "name", B(rng, P)); edi_nad(d, rng, P, "BE", bp.full, "name")
        d.t("FTX+PMD+++");
        if rng.random() < 0.4: d.t(rng.choice(["SALARY ", "EXPENSES ", "REFUND "])); Ident(bp, rng).mention(d, rng, ("upper", "initlast"))
        else: d.t(f"INVOICE {rng.randint(1000, 9999)}")
        d.t("'\n")
    d.t(f"CNT+2:{rng.randint(1, 3)}'\nUNT+{rng.randint(15, 40)}+1'\nUNZ+1+{ref(rng, '', 8)}'")
    return "edifact_paymul", d

# ---------------------------------------------------------------- tax forms
def put_addr_us(d, a):
    d.v(a.street, "street_address"); d.t(", "); d.v(a.city, "city"); d.t(", "); d.v(a.state, "state"); d.t(" "); d.v(a.zip, "postcode")

def gen_w2(rng, P):
    d = RDoc(); p = Person(rng, P); a = Address(rng, P); co = rng.choice(P.company); ca = Address(rng, P); w = rng.uniform(30000, 240000); yr = rng.choice([2025, 2026])
    d.t(f"{yr} W-2 and EARNINGS SUMMARY\n\n")
    if rng.random() < 0.5:
        d.t("Box a  Employee SSN ........ "); d.v(f"***-**-{p.ssn[-4:]}" if rng.random() < 0.4 else p.ssn, "ssn")
        d.t("\nBox b  Employer ID (EIN) .... "); d.I(ein(rng), "tax_id"); d.t("\nBox c  Employer ............ ")
        with d.inst(): d.v(co, "company"); d.t(" / "); put_addr_us(d, ca)
        d.t("\nBox e  Employee ............ "); d.v(f"{p.first} {p.last}", "name"); d.t("\nBox f  Address ............. "); put_addr_us(d, a)
    else:
        d.t("EMPLOYEE\n  "); d.v(p.full.upper(), "name"); d.t("\n  "); d.v(a.street.upper(), "street_address"); d.t("\n  "); d.v(a.city.upper(), "city"); d.t(" "); d.v(a.state, "state"); d.t(" "); d.v(a.zip, "postcode")
        d.t("\n  SSN "); d.v(p.ssn, "ssn"); d.t("\nEMPLOYER\n  ")
        with d.inst(): d.v(co.upper(), "company"); d.t("\n  "); d.v(ca.street.upper(), "street_address"); d.t("\n  "); d.v(ca.city.upper(), "city"); d.t(" "); d.v(ca.state, "state"); d.t(" "); d.v(ca.zip, "postcode")
        d.t("\n  FEIN "); d.I(ein(rng), "tax_id")
    d.t(f"\n\nWages (1) {w:,.2f}  Fed tax (2) {w * 0.16:,.2f}  SS wages (3) {w:,.2f}  SS tax (4) {w * 0.062:,.2f}\nMed wages (5) {w:,.2f}  Med tax (6) {w * 0.0145:,.2f}  12a {rng.choice('DEW')} {rng.uniform(1000, 23000):,.2f}  13 Retirement plan [X]\n")
    if rng.random() < 0.4: d.t(f"14 {rng.choice(['CASDI', 'NJ FLI', 'PARKING', 'TUITION'])} {rng.uniform(50, 2000):,.2f}\n")
    d.t(f"State {a.state} ID "); d.I(f"{rng.randint(10, 99)}{rng.randint(10**5, 10**6)}", "tax_id"); d.t(f"  State wages (16) {w:,.2f}  State tax (17) {w * 0.045:,.2f}\n")
    return "tax_w2", d

def gen_1099(rng, P):
    d = RDoc(); p = Person(rng, P); a = Address(rng, P); kind = rng.choice(["1099-INT", "1099-NEC", "1099-MISC"]); bank = B(rng, P, "US")
    payer = bank.name if kind == "1099-INT" else rng.choice(P.company); pa = Address(rng, P)
    d.t(f"Form {kind}  (Rev. January {rng.choice([2024, 2025])})  For calendar year {rng.choice([2025, 2026])}\n\nPAYER'S name, street address, city or town, state or province, country, ZIP, and telephone no.\n")
    with d.inst():
        d.v(payer, "company"); d.t("\n"); d.v(pa.street, "street_address"); d.t("\n"); d.v(pa.city, "city"); d.t(", "); d.v(pa.state, "state"); d.t(" "); d.v(pa.zip, "postcode"); d.t("  ")
        d.v(us_phone(rng), "phone_number"); d.t("\n\nPAYER'S TIN   "); d.v(ein(rng), "tax_id")
    d.t("      RECIPIENT'S TIN   "); d.v(rng.choice([p.ssn, f"XXX-XX-{p.ssn[-4:]}", f"***-**-{p.ssn[-4:]}"]), "ssn")
    d.t("\n\nRECIPIENT'S name\n"); d.v(p.full, "name"); d.t("\nStreet address (including apt. no.)\n"); d.v(a.street, "street_address"); d.t("\nCity or town, state or province, country, and ZIP or foreign postal code\n")
    d.v(a.city, "city"); d.t(", "); d.v(a.state, "state"); d.t(" "); d.v(a.zip, "postcode"); d.t("\n\nAccount number (see instructions)\n"); d.v(acct(rng, 6, 12), "account_number"); d.t("\n")
    if kind == "1099-INT":
        d.t("Payer's RTN (optional)  "); d.I(bank.aba, "bank_routing_number"); d.t(f"\n1 Interest income  ${money(rng, 10, 9000)}\n3 Interest on U.S. Savings Bonds and Treasury obligations  ${money(rng, 0, 500)}\n4 Federal income tax withheld  $0.00\n")
    elif kind == "1099-NEC": d.t(f"1 Nonemployee compensation  ${money(rng, 600, 90000)}\n4 Federal income tax withheld  ${money(rng, 0, 900)}\n")
    else: d.t(f"1 Rents  ${money(rng, 0, 30000)}\n3 Other income  ${money(rng, 600, 9000)}\n")
    d.t(f"State tax withheld  ${money(rng, 0, 500)}   State/Payer's state no.  {a.state} {rng.randint(10**6, 10**7)}\n")
    return "tax_1099", d

# ---------------------------------------------------------------- CSV / JSON exports
def gen_csv_payroll(rng, P):
    d = RDoc(); uk = rng.random() < 0.5; sep = rng.choice([",", ";"]) if uk else rng.choice([",", "\t"])
    cols = ["EmpNo", "Surname", "Forename", "NI Number" if uk else "SSN", "Birth Date", "Personal Email", "Role", "Cost Centre", "Start", "Bank", "Sort Code" if uk else "ABA", "Account No", "Pay"]
    d.t(sep.join(cols) + "\n")
    for _ in range(rng.randint(3, 8)):
        p = Person(rng, P); b = Bank(rng, P, SPLIT, "GB" if uk else "US")
        d.v(p.emp_id, "employee_id"); d.t(sep); d.v(p.last, "last_name"); d.t(sep); d.v(p.first, "first_name"); d.t(sep); d.v(nino(rng) if uk else p.ssn, "national_id" if uk else "ssn"); d.t(sep)
        d.v(fmt_date(p.dob, "eu" if uk else "us"), "date_of_birth"); d.t(sep); d.v(p.personal_email, "email"); d.t(sep); d.v(rng.choice(TITLES), "occupation"); d.t(sep + f"CC{rng.randint(100, 999)}" + sep)
        d.v(fmt_date(rand_date(rng, 2012, 2026), "eu" if uk else "us"), "date"); d.t(sep); d.I(b.name, "company"); d.t(sep)
        d.I(f"{b.sort[:2]}-{b.sort[2:4]}-{b.sort[4:]}" if uk else b.aba, "bank_routing_number"); d.t(sep); d.v(acct(rng, 8, 8) if uk else acct(rng, 8, 14), "account_number"); d.t(f"{sep}{rng.uniform(1200, 9000):.2f}\n")
    return "csv_payroll", d

def gen_csv_vendor(rng, P):
    d = RDoc(); sep = rng.choice([",", ";", "|"])
    d.t(sep.join(["vendor_no", "vendor_name", "contact_name", "contact_email", "contact_phone", "iban", "bic", "bank_name", "bank_city", "terms"]) + "\n")
    for _ in range(rng.randint(3, 8)):
        co = rng.choice(P.company); c = Person(rng, P, company_domain(co, rng)); b = Bank(rng, P, SPLIT, rng.choice(["GB", "DE", "FR", "NL", "ES", "IE"]))
        d.t(f"V{rng.randint(10000, 99999)}{sep}"); d.v(co, "company"); d.t(sep); d.v(c.full, "name"); d.t(sep); d.v(c.work_email, "email"); d.t(sep); d.v(intl_phone(rng), "phone_number"); d.t(sep)
        d.v(iban(rng, ibcc(b.cc), grouped=rng.random() < 0.3), "iban"); d.t(sep); d.I(b.bic, "swift_bic"); d.t(sep); d.I(b.name, "company"); d.t(sep); d.I(b.addr.town, "city"); d.t(f"{sep}{rng.choice(['NET30', 'NET45', 'NET60', 'COD'])}\n")
    return "csv_vendor_master", d

def J(d, ind, key, val=None, label=None, role=None, last=False, raw=None):
    d.t(f"{'  ' * ind}\"{key}\": ")
    if raw is not None: d.t(raw)
    else: d.t('"'); d.v(val, label, role) if label else d.t(val); d.t('"')
    d.t("\n" if last else ",\n")

def gen_json_bank(rng, P):
    d = RDoc(); p = Person(rng, P); a = Address(rng, P); b = B(rng, P, "US")
    d.t("{\n"); J(d, 1, "id", f"cus_{ref(rng, '', 14)}", "customer_id"); J(d, 1, "object", "customer"); J(d, 1, "name", p.full, "name"); J(d, 1, "email", p.personal_email, "email"); J(d, 1, "phone", p.mobile, "phone_number")
    d.t('  "address": {"line1": "'); d.v(a.street, "street_address"); d.t('", "line2": null, "city": "'); d.v(a.city, "city"); d.t('", "state": "'); d.v(a.state, "state"); d.t('", "postal_code": "'); d.v(a.zip, "postcode"); d.t('", "country": "US"},\n')
    J(d, 1, "created", raw=str(rng.randint(1700000000, 1790000000))); J(d, 1, "currency", "usd"); J(d, 1, "delinquent", raw="false")
    d.t('  "sources": {"object": "list", "data": [{"object": "bank_account", "id": "ba_' + ref(rng, "", 14) + '", "account_holder_name": "'); d.v(p.full, "name"); d.t('", "account_holder_type": "individual", "bank_name": "')
    d.I(b.name.upper(), "company"); d.t('", "routing_number": "'); d.I(b.aba, "bank_routing_number"); d.t('", "last4": "'); d.v(f"{rng.randint(1000, 9999)}", "account_number"); d.t('", "status": "verified"}]},\n')
    d.t('  "charges": [\n'); n = rng.randint(1, 4)
    for i in range(n):
        x = rand_date(rng, 2026, 2027); d.t(f'    {{"id": "py_{ref(rng, "", 12)}", "amount": {rng.randint(100, 900000)}, "created_date": "'); d.v(x.isoformat(), "date"); d.t('", "description": "')
        if rng.random() < 0.4: d.t("Payout to "); d.v(Person(rng, P).full, "name")
        else: d.t(f"Invoice {ref(rng, 'IN-', 6)}")
        d.t('", "metadata": {"order_id": "' + ref(rng, "", 8) + '"}}' + ("," if i < n - 1 else "") + "\n")
    d.t("  ]\n}\n")
    return "json_bank_transactions", d

def gen_json_hr(rng, P):
    d = RDoc(); co = rng.choice(P.company); p = Person(rng, P); b = B(rng, P, "US"); ca = Address(rng, P); ha = Address(rng, P)
    d.t('{"workers": [{\n'); J(d, 1, "associateOID", f"G3{ref(rng, '', 12)}"); J(d, 1, "workerID", p.emp_id, "employee_id")
    d.t('  "person": {\n    "legalName": {"givenName": "'); d.v(p.first, "first_name"); d.t('", "familyName1": "'); d.v(p.last, "last_name"); d.t('"},\n')
    J(d, 2, "birthDate", p.dob.isoformat(), "date_of_birth"); d.t('    "governmentIDs": [{"idValue": "'); d.v(p.ssn, "ssn"); d.t('", "nameCode": {"codeValue": "SSN"}}],\n')
    d.t('    "communication": {"emails": [{"emailUri": "'); d.v(p.personal_email, "email"); d.t('"}], "mobiles": [{"formattedNumber": "'); d.v(p.mobile, "phone_number"); d.t('"}]},\n')
    d.t('    "legalAddress": {"lineOne": "'); d.v(ha.street, "street_address"); d.t('", "cityName": "'); d.v(ha.city, "city"); d.t('", "countrySubdivisionLevel1": {"codeValue": "'); d.v(ha.state, "state"); d.t('"}, "postalCode": "'); d.v(ha.zip, "postcode"); d.t('"}\n  },\n')
    d.t('  "workAssignments": [{"jobTitle": "'); d.v(rng.choice(TITLES), "occupation"); d.t('", "hireDate": "'); d.v(rand_date(rng, 2010, 2026).isoformat(), "date"); d.t(f'", "payCycleCode": "{rng.choice(["BIWEEKLY", "MONTHLY"])}"}}],\n')
    d.t('  "payDistributions": [{"depositAccount": {"financialParty": {"nameCode": {"shortName": "'); d.I(b.name, "company"); d.t('"}, "routingTransitID": {"idValue": "'); d.I(b.aba, "bank_routing_number")
    d.t('"}}, "BBAN": "'); d.v(acct(rng, 8, 14), "account_number"); d.t(f'", "typeCode": "{rng.choice(["CHECKING", "SAVINGS"])}"}}, "distributionPercentage": 100}}],\n')
    d.t('  "employer": {"legalName": "'); d.I(co, "company"); d.t('", "FEIN": "'); d.I(ein(rng), "tax_id"); d.t('", "address": {"lineOne": "'); d.I(ca.street, "street_address"); d.t('", "cityName": "'); d.I(ca.city, "city"); d.t('", "postalCode": "'); d.I(ca.zip, "postcode"); d.t('"}}\n}]}\n')
    return "json_hr_record", d

GENERATORS = [(gen_pain001, 18), (gen_pacs008, 16), (gen_camt053, 14), (gen_camt054, 10), (gen_mt103, 18), (gen_mt940, 14), (gen_fix_exec, 8), (gen_fix_alloc, 5), (gen_fix_tcr, 5),
              (gen_nacha, 14), (gen_edi_invoic, 8), (gen_edi_paymul, 8), (gen_w2, 12), (gen_1099, 12), (gen_csv_payroll, 10), (gen_csv_vendor, 8), (gen_json_bank, 10), (gen_json_hr, 10)]
P_GLOBAL: list = []

def build(seed=SEED, split=SPLIT, prefix=PREFIX):
    rng = random.Random(seed); P = Pools(split); P_GLOBAL[:] = [P]; rows = []
    plan = [g for g, n in GENERATORS for _ in range(n)]; rng.shuffle(plan); assert len(plan) == 200
    for i, g in enumerate(plan):
        doc_type, d = g(rng, P); text, spans = d.build()
        rows.append({"id": f"{prefix}_{i:04d}", "source": "synthetic_payments_struct", "domain": "finance", "fmt": "structured", "doc_type": doc_type, "text": text, "spans": spans})
    return rows

if __name__ == "__main__":
    out = os.path.join(ROOT, "data", "eval", f"{PREFIX}.jsonl"); rows = build()
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} docs -> {os.path.relpath(out, ROOT)}")
