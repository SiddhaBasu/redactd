"""WORK pack v2 (HARD), HELD-OUT split. Lives ONLY on claude/research-heldout. Never merge, never tune on it.

    python data/tools/heldout/gen_work_hard_ho.py   -> data/eval/heldout_work_hard.jsonl (200 docs, seed 9047113)

Separate generator from data/tools/gen_work_hard.py (different templates: reply-all chains with Outlook
"Last, First" recipients and calendar invites, Teams meeting chat with guests, interview debriefs, absence requests,
pasted spreadsheets, calibration notes, Okta JSON logs, OCR rail/taxi receipts, contractor agreements) and the other
half of every value pool. Same hardening helpers (data/tools/synth_hard.py) and the same gold policy.
"""
from __future__ import annotations
import datetime as dt, json, os, random, sys
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from synth_common import *  # noqa: F401,F403
from synth_common import ROOT
from synth_hard import *  # noqa: F401,F403

SEED = 9047113; SPLIT = "heldout"
JOBS = ["Lead Accountant", "Solutions Architect", "Paralegal", "Data Analyst", "Chief of Staff", "Technical Writer", "Benefits Administrator",
        "Regional Sales Manager", "QA Engineer", "Internal Auditor", "Site Reliability Engineer", "People Partner", "Procurement Lead", "Business Analyst"]
DEPTS = ["Finance Systems", "Field Sales EMEA", "Clinical Ops", "Internal Audit", "Developer Relations", "Corporate Development", "Benefits", "Site Reliability"]

def ctx(rng, P):
    co = rng.choice(P.company); dom = company_domain(co, rng); ids = []; fs = set(); ls = set()
    while len(ids) < 7:
        p = Person(rng, P, dom)
        if p.first in fs or p.last in ls or p.first[:3] in {f[:3] for f in fs}: continue
        fs.add(p.first); ls.add(p.last); p.title = rng.choice(JOBS); ids.append(Ident(p, rng, dom))
    return NS(co=co, dom=dom, ids=ids, other=rng.choice([c for c in P.company if c != co]), dept=rng.choice(DEPTS), proj=rng.choice(["Kestrel", "Bluebird", "Saffron", "Tidepool", "Wayfinder"]))

def DT(rng, style=None):
    x = rand_date(rng, 2026, 2027); return (fmt_date(x, style) if style else any_date(rng, x), "date")

def chatter(d, rng, c, b):
    rng.choice([
        lambda: (d.t("Looping in "), b.mention(d, rng, ("nick", "first")), d.t(f" who knows the {c.proj} history. ")),
        lambda: (b.mention(d, rng, ("init",)), d.t(f" will present; {trap_eponym(rng)} again, sorry. ")),
        lambda: (d.t("Alt contact: "), b.mention(d, rng, ("first",)), d.t(" — "), d.v(obfuscated_email(b.p, c.dom, rng), "email"), d.t(" / "), d.v(intl_phone(rng), "phone_number"), d.t(". ")),
        lambda: (d.t("Profile for the panel: "), d.v(f"https://www.linkedin.com/in/{slug(b.p.first)}-{slug(b.p.last)}-{rng.randint(100, 999)}a", "url"), d.t(". ")),
        lambda: (d.t(f"Not to be confused with {trap_code(rng)} or {trap_tool(rng)}. "),),
        lambda: (d.t("As "), d.t(trap_role(rng)), d.t(" said, "), b.mention(d, rng, ("lastfirst", "initlast")), d.t(" owns sign-off until "), d.v(*DT(rng)), d.t(". ")),
    ])()

def gen_replyall(rng, P):
    c = ctx(rng, P); a = c.ids[0]; d = Doc()
    d.t("From: "); d.v(f"{a.p.last}, {a.p.first}", "name"); d.t(" <"); d.v(a.p.work_email, "email"); d.t(">\nTo: ")
    for i, x in enumerate(c.ids[1:4]):
        if i: d.t("; ")
        d.v(f"{x.p.last}, {x.p.first}", "name"); d.t(rng.choice([" (" + c.dept + ")", ""]))
    d.t("\nSubject: Invitation: "); d.t(f"{c.proj} steering @ "); when = dt.datetime.combine(rand_date(rng, 2026, 2027), dt.time(rng.randint(8, 17), rng.choice([0, 30])))
    d.v(when.strftime("%a %b %d, %Y %I:%M%p").replace(" 0", " "), "date_time"); d.t(f" ({trap_tool(rng)})\n\nOrganizer: "); a.mention(d, rng, ("full",)); d.t("\nAttendees: ")
    for i, x in enumerate(c.ids[1:5]):
        if i: d.t(", ")
        d.v(x.p.work_email, "email")
    d.t("\n\n")
    for x in rng.sample(c.ids[1:], rng.randint(2, 3)):
        d.t("Re: "); x.mention(d, rng, ("first", "nick", "init")); d.t(": "); chatter(d, rng, c, rng.choice([y for y in c.ids if y is not x])); d.t("\n")
    d.t("\n-- \n"); a.mention(d, rng, ("full",)); d.t(" ("); d.t(rng.choice(["they/them", "she/her", "he/him"])); d.t(")\n"); d.v(a.p.title, "occupation"); d.t(" · "); d.v(c.co, "company"); d.t("\n")
    d.v(f"https://www.linkedin.com/in/{slug(a.p.first)}{slug(a.p.last)}", "url"); d.t("\n")
    return "email_thread", d

def gen_teams_meeting_chat(rng, P):
    c = ctx(rng, P); d = Doc(); g = Ident(Person(rng, P), rng); t = dt.datetime.combine(rand_date(rng, 2026, 2027), dt.time(rng.randint(8, 16), rng.randint(0, 59)))
    d.t(f"Meeting chat — {c.proj} demo\n")
    ppl = c.ids[:4]
    for _ in range(rng.randint(7, 12)):
        t += dt.timedelta(seconds=rng.randint(20, 400)); s = rng.choice(ppl + [g])
        d.v(t.strftime("%I:%M:%S %p").lstrip("0"), "time"); d.t(" ")
        if s is g: d.v(g.p.full, "name"); d.t(" (Guest)")
        else: s.mention(d, rng, ("full", "lastfirst"))
        d.t(": ")
        b = rng.choice([x for x in c.ids if x is not s])
        rng.choice([lambda: (d.t("can everyone see my screen?"),), lambda: (d.t("@"), b.mention(d, rng, ("full",)), d.t(" you're on mute")),
                    lambda: (d.t("recording link goes to "), d.v(b.p.work_email.replace("@", " at ").replace(".", " dot "), "email")),
                    lambda: (d.t("dial-in for "), d.v(g.p.first, "first_name"), d.t(": "), d.v(intl_phone(rng), "phone_number")),
                    lambda: (d.t("Q from "), b.mention(d, rng, ("init", "nick")), d.t(f": does this replace {trap_tool(rng)}?")),
                    lambda: (d.t("slides: "), d.v(f"https://{slug(c.co)[:8]}.sharepoint.com/sites/{c.dept.replace(' ', '')}/Shared Documents/{b.p.first}_{b.p.last}_draft.pptx", "url")),
                    lambda: (d.t("👏👏"),), lambda: (d.t(f"ticket is {trap_code(rng)}"),)])()
        d.t("\n")
    return "chat_log", d

def gen_debrief(rng, P):
    c = ctx(rng, P); cand = Ident(Person(rng, P), rng); d = Doc(); panel = c.ids[:4]
    d.t("Interview debrief — "); d.v(rng.choice(JOBS), "occupation"); d.t(" ("); d.t(f"REQ{rng.randint(10000, 99999)}"); d.t(")\nCandidate: "); cand.mention(d, rng, ("full",)); d.t(" · ")
    d.v(cand.p.personal_email, "email"); d.t(" · "); d.v(spaced_phone(rng), "phone_number"); d.t("\nCurrent employer: "); d.v(c.other, "company"); d.t("\nPanel: ")
    for i, x in enumerate(panel):
        if i: d.t(" / ")
        d.v(x.ini, "name")
    d.t("\n\n")
    for x in panel:
        x.mention(d, rng, ("init",)); d.t(": ");
        rng.choice([lambda: (d.t("Strong hire. "), cand.mention(d, rng, ("first", "nick")), d.t(f" walked through {trap_eponym(rng)} cleanly. ")),
                    lambda: (d.t("Lean no. "), cand.mention(d, rng, ("first",)), d.t(" couldn't explain the gap ("), d.v(*DT(rng)), d.t(" to "), d.v(*DT(rng)), d.t("). ")),
                    lambda: (d.t("Reference "), d.v(Person(rng, P).full, "name"), d.t(" (ex-manager) called back on "), d.v(intl_phone(rng), "phone_number"), d.t(", positive. ")),
                    lambda: (d.t("Comp ask is above band; "), d.t(trap_role(rng)), d.t(" to decide. "))])()
        d.t("\n")
    d.t("\nDecision: "); d.t(rng.choice(["offer", "hold", "reject"])); d.t(" — recorded by "); c.ids[4].mention(d, rng, ("full", "initlast")); d.t(" on "); d.v(*DT(rng)); d.t("\n")
    return "meeting_notes", d

def gen_absence(rng, P):
    c = ctx(rng, P); e, m = c.ids[:2]; d = Doc(); st, pc, city, ctry = eu_addr(rng, SPLIT)
    d.t("Absence request (form + email)\n\nName: "); e.mention(d, rng, ("lastfirst", "upper")); d.t("   Staff no.: "); d.v(e.p.emp_id, "employee_id"); d.t("\nType: "); d.t(rng.choice(["Sick leave", "Compassionate leave", "Unpaid leave"]))
    d.t("\nFrom "); d.v(*DT(rng, "eu")); d.t(" to "); d.v(*DT(rng, "eu")); d.t("\nAddress while absent: "); d.v(st, "street_address"); d.t(", "); d.v(pc, "postcode"); d.t(" "); d.v(city, "city"); d.t(", "); d.v(ctry, "country")
    d.t("\nEmergency contact: "); k = Ident(Person(rng, P), rng); k.mention(d, rng, ("full",)); d.t(" ("); d.t(rng.choice(["partner", "parent", "sibling"])); d.t(") "); d.v(intl_phone(rng), "phone_number")
    d.t("\n\n---\nHi "); m.mention(d, rng, ("first", "nick")); d.t(", as discussed — "); e.mention(d, rng, ("first",)); d.t(" will be off for a few weeks. Please don't share details beyond "); d.t(trap_role(rng))
    d.t(". Their personal email is "); d.v(e.p.personal_email, "email"); d.t(f" if anything urgent. Logged under {trap_code(rng)}.\n"); c.ids[2].mention(d, rng, ("init", "first")); d.t(" (People team)\n")
    return "hr_record", d

def gen_sheet_paste(rng, P):
    c = ctx(rng, P); d = Doc()
    d.t("pasted from Google Sheets — 'payroll changes (DO NOT SHARE)'\nname\temail\tcountry\tiban\tnew salary\tnote\n")
    for x in c.ids[:rng.randint(4, 7)]:
        d.v(f"{x.p.first.lower()} {x.p.last.lower()}", "name"); d.t("\t"); d.v(x.p.work_email, "email"); d.t("\t"); cc = rng.choice(["DE", "FR", "NL", "ES", "IE"]); d.v({"DE": "Germany", "FR": "France", "NL": "Netherlands", "ES": "Spain", "IE": "Ireland"}[cc], "country")
        d.t("\t"); d.v(iban(rng, cc, grouped=rng.random() < 0.5), "iban"); d.t(f"\t{rng.randint(40, 160) * 1000:,}\t")
        rng.choice([lambda: d.t("promo"), lambda: (d.t("per "), rng.choice(c.ids).mention(d, rng, ("init",))), lambda: d.t(trap_code(rng)), lambda: d.t("")])()
        d.t("\n")
    d.t("\n(cols F-H hidden)\n")
    return "comp_table", d

def gen_calibration(rng, P):
    c = ctx(rng, P); d = Doc()
    d.t(f"Calibration session — {c.dept}, notes by "); c.ids[0].mention(d, rng, ("initlast",)); d.t("\n\n")
    for x in c.ids[1:rng.randint(4, 7)]:
        x.mention(d, rng, ("init", "first", "nick")); d.t(rng.choice([" → 4 (exceeds). ", " → 3. ", " → 2, PIP discussed. "]))
        rng.choice([lambda: (d.t("Carried the "), d.v(c.other, "company"), d.t(" migration. ")),
                    lambda: (d.t("Compare with "), rng.choice(c.ids).mention(d, rng, ("first",)), d.t(" last cycle. ")),
                    lambda: (d.t(f"Promo case uses {trap_eponym(rng)}; "), d.t(trap_role(rng)), d.t(" unconvinced. ")),
                    lambda: (d.t("Was on leave until "), d.v(*DT(rng)), d.t(". "))])()
        d.t("\n")
    return "perf_review", d

def gen_okta(rng, P):
    c = ctx(rng, P); u, a = c.ids[:2]; d = Doc()
    d.t("Access request: "); u.mention(d, rng, ("full",)); d.t(f" needs {c.dept} share + {trap_tool(rng)} admin. Approver: "); a.mention(d, rng, ("first", "init")); d.t("\n\nRelated Okta events:\n")
    for _ in range(rng.randint(2, 4)):
        d.t('{"published":"'); d.v(f"{fmt_date(rand_date(rng, 2026, 2027), 'iso')}T{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}.000Z", "date_time")
        d.t('","eventType":"user.session.start","actor":{"alternateId":"'); d.v(u.p.work_email, "email"); d.t('","displayName":"'); d.v(u.p.full, "name")
        d.t('"},"client":{"ipAddress":"'); d.v(ipv4(rng), "ipv4"); d.t('","device":"'); d.t(rng.choice(["Computer", "Mobile"])); d.t('"},"outcome":{"result":"'); d.t(rng.choice(["SUCCESS", "FAILURE"])); d.t('"}}\n')
    d.t("\nNote from "); a.mention(d, rng, ("nick", "first")); d.t(": approved; device S/N "); d.v(serial(rng), "device_identifier"); d.t(f", hostname {trap_code(rng)}.\n")
    return "it_ticket", d

def gen_rail_receipt(rng, P):
    c = ctx(rng, P); e = c.ids[0]; d = Doc(); cty = rng.choice(P.uk_city)
    d.t("[OCR] NATIONAL RAIL / TAXI RECEIPT\nPassenger: "); e.mention(d, rng, ("upper", "initlast")); d.t("\nJourney: "); d.v(cty[0], "city"); d.t(" → "); d.v(rng.choice(P.uk_city)[0], "city")
    d.t("\nDate: "); d.v(fmt_date(rand_date(rng, 2026, 2027), "eu"), "date"); d.t("  Dep "); d.v(rand_time(rng, False), "time"); d.t("\nRailcard: "); d.t(rng.choice(["16-25", "Two Together", "None"]))
    d.t(f"\nFare GBP {rng.uniform(8, 190):.2f}  Ticket no. {rng.randint(10**9, 10**10)}\nPaid "); d.v(rng.choice(["MASTERCARD ", "VISA DEBIT "]) + "**** " + card(rng, False)[-4:], "credit_debit_card")
    d.t("\n\nClaim note: "); e.mention(d, rng, ("first",)); d.t(" travelled to meet "); d.v(c.other, "company"); d.t(" re "); d.t(c.proj); d.t("; approver "); c.ids[1].mention(d, rng, ("init",)); d.t(".\n")
    return "expense_report", d

def gen_contractor(rng, P):
    c = ctx(rng, P); k = Ident(Person(rng, P), rng); d = Doc(); flat, city, pc, state = in_addr(rng, SPLIT)
    d.t("INDEPENDENT CONTRACTOR AGREEMENT (summary sheet)\nClient: "); d.v(c.co, "company"); d.t("\nContractor: "); k.mention(d, rng, ("full",)); d.t(" (\"Contractor\"), trading as "); d.v(f"{k.p.last} Consulting", "company")
    d.t("\nAddress: "); d.v(flat, "street_address"); d.t(", "); d.v(city, "city"); d.t(" "); d.v(pc, "postcode"); d.t("\nPAN: "); d.v(pan(rng), "tax_id"); d.t("   GSTIN: "); d.v(f"{rng.randint(10, 37)}{pan(rng)}1Z{rng.randint(1, 9)}", "tax_id")
    d.t("\nRemittance: SWIFT "); d.v(bic(rng, "IN"), "swift_bic"); d.t(", a/c "); put_split(d, acct(rng, 12, 16), "account_number", rng); d.t("\nTerm: "); d.v(*DT(rng, "dmy")); d.t(" to "); d.v(*DT(rng, "dmy"))
    d.t(f"\nRate: USD {rng.randint(25, 120)}/hr, invoiced monthly via {trap_tool(rng)}.\nClient contact: "); c.ids[0].mention(d, rng, ("full",)); d.t(" ("); d.v(c.ids[0].p.title, "occupation"); d.t("); backup "); c.ids[1].mention(d, rng, ("nick", "first")); d.t(".\n")
    d.t("Signed: "); d.v(k.ini, "name"); d.t(" / "); c.ids[0].mention(d, rng, ("init",)); d.t("\n")
    return "offer_letter", d

GENERATORS = [(gen_replyall, 35), (gen_teams_meeting_chat, 30), (gen_debrief, 25), (gen_absence, 20), (gen_sheet_paste, 20), (gen_calibration, 15),
              (gen_okta, 20), (gen_rail_receipt, 15), (gen_contractor, 20)]
OCR_TYPES = {"expense_report": 0.02}

def build(seed=SEED):
    rng = random.Random(seed); P = Pools(SPLIT); rows = []
    plan = [g for g, n in GENERATORS for _ in range(n)]; rng.shuffle(plan)
    for i, g in enumerate(plan):
        doc_type, d = g(rng, P); text, spans = d.build()
        if doc_type in OCR_TYPES and rng.random() < 0.7: text = ocr_noise(text, rng, OCR_TYPES[doc_type])
        rows.append({"id": f"heldout_work_hard_{i:04d}", "source": "synthetic_work_hard_heldout", "domain": "work",
                     "fmt": "structured" if doc_type in ("comp_table", "it_ticket", "expense_report") else "unstructured", "doc_type": doc_type, "text": text, "spans": spans})
    return rows

if __name__ == "__main__":
    out = os.path.join(ROOT, "data", "eval", "heldout_work_hard.jsonl"); rows = build()
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} docs -> {os.path.relpath(out, ROOT)}")
