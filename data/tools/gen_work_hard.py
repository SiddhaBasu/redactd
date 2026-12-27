"""WORK pack v2 (HARD), DEV split. Templates + seeded random values, no LLM.

    python data/tools/gen_work_hard.py      -> data/eval/dev_work_hard.jsonl (200 docs, seed 20261220)

Harder than dev_work: free-text narrative; people under several surface forms in one document (full name,
"Last, First", "F. Last", first name, nickname, initials); obfuscated emails; spaced / international phones; personal
URLs and file paths that embed a login or a name; identifiers wrapped across lines or table cells; typos; OCR noise
on scanned receipts; non-US formats; and look-alike traps that are NOT gold (ID-shaped product codes, public
products and companies used as tools, eponyms, generic roles). Helpers and the policy: data/tools/synth_hard.py and
research/data/DATASHEET.md. The held-out twin is a separate generator on claude/research-heldout.
"""
from __future__ import annotations
import datetime as dt, json, os, random, sys
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth_common import *  # noqa: F401,F403
from synth_common import ROOT
from synth_hard import *  # noqa: F401,F403

SEED = 20261220; SPLIT = "dev"

def ctx(rng, P):
    co = rng.choice(P.company); dom = company_domain(co, rng); ids = []; fs = set(); ls = set()
    while len(ids) < 7:
        p = Person(rng, P, dom)
        if p.first in fs or p.last in ls or p.first[:3] in {f[:3] for f in fs}: continue
        fs.add(p.first); ls.add(p.last); p.title = rng.choice(TITLES); ids.append(Ident(p, rng, dom))
    return NS(co=co, dom=dom, ids=ids, other=rng.choice([c for c in P.company if c != co]), prod=rng.choice(PRODUCTS), team=rng.choice(TEAMS))

def DT(rng, style=None):
    x = rand_date(rng, 2026, 2027); return (fmt_date(x, style) if style else any_date(rng, x), "date")

NARR = [
    lambda d, r, c, a, b: (d.t("Spoke to "), b.mention(d, r, ("nick", "first")), d.t(f" from {c.team} — they still haven't seen the {c.prod} numbers. "), d.t(f"Can {trap_role(r)} chase? ")),
    lambda d, r, c, a, b: (d.t("FYI "), b.mention(d, r, ("init",)), d.t(" signed off on the vendor change, but only after "), d.v(c.other, "company"), d.t(f" agreed to {trap_code(r)}. ")),
    lambda d, r, c, a, b: (d.t("Per "), b.mention(d, r, ("initlast", "lastfirst", "full")), d.t(", the new joiner starts "), d.v(*DT(r)), d.t(f"; laptop request is in {trap_tool(r)}. ")),
    lambda d, r, c, a, b: (d.t("If you can't reach me, "), b.mention(d, r, ("first", "nick")), d.t(" is on "), d.v(spaced_phone(r), "phone_number"), d.t(" or "), d.v(obfuscated_email(b.p, c.dom, r), "email"), d.t(". ")),
    lambda d, r, c, a, b: (d.t(f"We used {trap_eponym(r)} to argue for it; "), b.mention(d, r, ("first", "init")), d.t(" wasn't convinced. ")),
    lambda d, r, c, a, b: (d.t("The deck is on OneDrive: "), d.v(f"https://{slug(c.co)[:10]}-my.sharepoint.com/personal/{slug(b.p.first)}_{slug(b.p.last)}_{c.dom.replace('.', '_')}/Documents/{c.prod}-plan.pptx", "url"), d.t(" ")),
    lambda d, r, c, a, b: (d.t("Book time with "), b.mention(d, r, ("nick",)), d.t(" via "), d.v(f"https://calendly.com/{slug(b.p.first)}-{slug(b.p.last)}", "url"), d.t(f" — not the {trap_tool(r)} link. ")),
    lambda d, r, c, a, b: (d.t("Reminder: "), b.mention(d, r, ("full",)), d.t(" is out "), d.v(*DT(r)), d.t(" – "), d.v(*DT(r)), d.t(f"; {trap_role(r)} covers approvals. ")),
]

def narrative(d, rng, c, a, k=3):
    for f in rng.sample(NARR, k):
        b = rng.choice([x for x in c.ids if x is not a]); f(d, rng, c, a, b)

def gen_fwd_thread(rng, P):
    c = ctx(rng, P); a, b, x = c.ids[:3]; d = Doc()
    d.t("Fwd: Fwd: RE: " + c.prod + " access + offsite\n\n")
    for depth, (s, t) in enumerate([(a, b), (b, x), (x, a)][:rng.randint(2, 3)]):
        pre = "> " * depth
        d.t(pre + "From: "); s.mention(d, rng, ("full", "lastfirst", "upper")); d.t(" <"); d.v(s.p.work_email, "email"); d.t(">\n")
        d.t(pre + "Sent: "); d.v(f"{rand_date(rng, 2026, 2027).strftime('%d %B %Y')} {rand_time(rng, False)}", "date_time"); d.t("\n" + pre + "To: ")
        t.mention(d, rng, ("full", "lastfirst")); d.t("\n" + pre + "\n" + pre)
        t.mention(d, rng, ("first", "nick")); d.t(" —\n" + pre); narrative(d, rng, c, s, rng.randint(2, 3)); d.t("\n" + pre + "\n" + pre)
        s.mention(d, rng, ("init", "first", "nick")); d.t("\n")
        if rng.random() < 0.5: d.t(pre + "Sent from my iPhone\n")
        d.t(pre + "\n")
    return "email_thread", d

def gen_chat_hard(rng, P):
    c = ctx(rng, P); d = Doc(); ppl = c.ids[:rng.randint(3, 5)]
    t = dt.datetime.combine(rand_date(rng, 2026, 2027), dt.time(rng.randint(7, 11), rng.randint(0, 59)))
    d.t(f"#{c.team.lower().replace(' ', '-').replace('&', 'and')}  (thread export)\n")
    acts = [lambda a, b: (d.t("@"), d.v(typo(b.p.handle, rng) if rng.random() < 0.3 else b.p.handle, "user_name"), d.t(f" can u look at {trap_code(rng)}? it's blocking")),
            lambda a, b: (d.t("ask "), b.mention(d, rng, ("nick", "init")), d.t(", they did the last payroll run")),
            lambda a, b: (d.t("file's at "), d.t("C:\\Users\\"), d.v(b.p.handle, "user_name"), d.t(f"\\Desktop\\Offer_"), d.v(f"{b.p.first}_{b.p.last}", "name"), d.t("_2026.pdf")),
            lambda a, b: (d.t("my cell "), d.v(spaced_phone(rng), "phone_number"), d.t(" if slack dies again")),
            lambda a, b: (d.t("lol "), b.mention(d, rng, ("first",)), d.t(f" just called {trap_tool(rng)} 'the spreadsheet'")),
            lambda a, b: (d.t("+1 to what "), b.mention(d, rng, ("init",)), d.t(" said")),
            lambda a, b: (d.t("who's the PM for "), d.t(c.prod), d.t("? "), d.t(trap_role(rng)), d.t(" says it's "), b.mention(d, rng, ("full", "first"))),
            lambda a, b: (d.t("new address for the gift: "), d.v(f"{rng.randint(2, 999)} {rng.choice(P.street)}", "street_address"), d.t(", "), d.v(rng.choice(P.city)[0], "city"), d.t(" (it's "), b.mention(d, rng, ("nick",)), d.t("'s place)")),
            lambda a, b: (d.t("ok"),), lambda a, b: (d.t("on it 👍"),)]
    for _ in range(rng.randint(8, 14)):
        a = rng.choice(ppl); b = rng.choice([x for x in c.ids if x is not a]); t += dt.timedelta(minutes=rng.randint(0, 25))
        d.v(t.strftime("%H:%M"), "time"); d.t(" "); d.v(a.p.handle, "user_name"); d.t(": "); rng.choice(acts)(a, b); d.t("\n")
    return "chat_log", d

def gen_minutes_hard(rng, P):
    c = ctx(rng, P); d = Doc(); ppl = c.ids[:5]
    d.t(f"{c.team} weekly — notes (rough)\n"); d.v(fmt_date(rand_date(rng, 2026, 2027), rng.choice(["eu", "dmy", "short"])), "date"); d.t(f", {trap_eponym(rng)}\n\nPresent: ")
    for i, p in enumerate(ppl[:-1]):
        if i: d.t(", ")
        p.mention(d, rng, ("init", "first", "full"))
    d.t("; "); ppl[-1].mention(d, rng, ("first",)); d.t(" joined late\n\n")
    for _ in range(rng.randint(3, 5)):
        a = rng.choice(ppl); d.t("- "); narrative(d, rng, c, a, 1); d.t("\n")
    d.t("\nActions\n")
    for p in rng.sample(ppl, 3):
        d.t("  "); p.mention(d, rng, ("init",)); d.t(f": {rng.choice(['follow up', 'draft', 'send', 'check'])} {rng.choice(['budget', 'contract', 'hiring plan', trap_code(rng)])} — ")
        d.v(*DT(rng, rng.choice(["eu", "short"]))); d.t("\n")
    return "meeting_notes", d

def gen_hr_case(rng, P):
    c = ctx(rng, P); e, m, hr = c.ids[:3]; d = Doc()
    d.t("CASE NOTE — employee relations (confidential)\nCase ref: ER-" + str(rng.randint(1000, 9999)) + "   Opened: "); d.v(*DT(rng)); d.t("\nEmployee: ")
    e.mention(d, rng, ("lastfirst",)); d.t(" ("); d.v(e.p.emp_id, "employee_id"); d.t(")   Manager: "); m.mention(d, rng, ("initlast", "full")); d.t("\n\n")
    d.t("Summary: "); e.mention(d, rng, ("first", "nick")); d.t(" raised a concern that "); m.mention(d, rng, ("first",))
    d.t(f" changed the rota without notice. {trap_role(rng).capitalize()} was informed. ")
    e.mention(d, rng, ("first",)); d.t(" asked that we contact them on their personal number, "); d.v(e.p.mobile, "phone_number"); d.t(", not via "); d.t(trap_tool(rng)); d.t(".\n\n")
    d.t("Meeting held "); d.v(*DT(rng)); d.t(" at "); d.v(rand_time(rng), "time"); d.t(" with "); hr.mention(d, rng, ("full",)); d.t(" (HR) taking notes. ")
    m.mention(d, rng, ("init",)); d.t(" accepted the feedback. Outcome: informal resolution; review on "); d.v(*DT(rng)); d.t(".\n")
    d.t("Home address on file: "); a = Address(rng, P); put_address(d, a); d.t("\nDOB: "); d.v(fmt_date(e.p.dob, "eu"), "date_of_birth"); d.t(f"\nNote: do not confuse with ER-{rng.randint(1000, 9999)} ({trap_code(rng)}).\n")
    return "hr_record", d

def gen_comp_wrapped(rng, P):
    c = ctx(rng, P); d = Doc()
    d.t(f"Salary review — {c.team} (PDF export)\n\n+----------------------+--------------------+-----------+----------+\n| Employee             | Title              | Base      | NI / SSN |\n+----------------------+--------------------+-----------+----------+\n")
    for x in c.ids[:rng.randint(4, 6)]:
        nm = f"{x.p.last}, {x.p.first}"; idv = rng.choice([nino(rng), x.p.ssn])
        lab = "national_id" if idv[0].isalpha() else "ssn"
        d.t("| ");
        if len(nm) > 20:
            cut = nm.index(", ") + 1; d.v(nm[:cut] + "\n| " + nm[cut + 1:], "name"); d.t(" " * max(1, 20 - len(nm[cut + 1:])))
        else: d.v(nm, "name"); d.t(" " * (21 - len(nm)))
        d.t("| "); d.v(x.p.title[:18], "occupation"); d.t(" " * (19 - len(x.p.title[:18])) + f"| {rng.randint(40, 230) * 1000:>9,} | ")
        put_split(d, idv, lab, rng, width=6); d.t(" |\n")
    d.t("+----------------------+--------------------+-----------+----------+\n")
    d.t(f"Prepared by "); c.ids[-1].mention(d, rng, ("init",)); d.t(f" for {trap_role(rng)}; bands per {trap_code(rng)}. Figures in USD/GBP.\n")
    return "comp_table", d

def gen_review_narr(rng, P):
    c = ctx(rng, P); e = c.ids[0]; d = Doc()
    d.t("Mid-year check-in — "); e.mention(d, rng, ("full",)); d.t("\nWritten by "); c.ids[1].mention(d, rng, ("full",)); d.t(", "); d.v(c.ids[1].p.title, "occupation"); d.t("\n\n")
    for _ in range(rng.randint(3, 5)):
        b = rng.choice(c.ids[1:])
        rng.choice([lambda: (e.mention(d, rng, ("first", "nick")), d.t(" has grown a lot since the "), d.t(c.prod), d.t(" launch. "), b.mention(d, rng, ("first",)), d.t(" called them 'the glue of the team'. ")),
                    lambda: (d.t("Peer feedback ("), b.mention(d, rng, ("init",)), d.t(", "), c.ids[2].mention(d, rng, ("init",)), d.t(f") is consistent: strong on {trap_eponym(rng)}, weaker on written updates. ")),
                    lambda: (d.t("Concern: "), e.mention(d, rng, ("first",)), d.t(" missed the "), d.v(*DT(rng)), d.t(f" deadline after a family emergency; {trap_role(rng)} approved extra leave. ")),
                    lambda: (d.t("Goal: shadow "), b.mention(d, rng, ("full", "nick")), d.t(" on the "), d.v(c.other, "company"), d.t(" account. "))])()
    d.t(f"\n\nRating: on track (not shared with {trap_tool(rng)} until calibration).\n")
    return "perf_review", d

def gen_ticket_paths(rng, P):
    c = ctx(rng, P); u, t = c.ids[:2]; d = Doc(); host = f"LT-{rng.randint(10000, 99999)}"
    d.t(f"Incident {trap_code(rng).split()[-1]}: OneDrive sync failure on {host}\nReporter: "); u.mention(d, rng, ("full",)); d.t("  Assignee: "); t.mention(d, rng, ("first", "init")); d.t("\n\n")
    d.t("User says sync stopped after the "); d.t(trap_tool(rng)); d.t(" update. Paths affected:\n")
    for _ in range(rng.randint(2, 3)):
        d.t("  C:\\Users\\"); d.v(u.p.handle, "user_name"); d.t(f"\\OneDrive - {c.co}\\{rng.choice(['HR', 'Finance', 'Personal'])}\\");
        d.v(f"{u.p.last}_{u.p.first}", "name"); d.t(f"_{rng.choice(['payslips', 'visa', 'tax'])}_2026.zip\n")
    d.t("  /Users/"); d.v(u.p.handle, "user_name"); d.t("/Library/Logs/sync.log\n\nLog:\n")
    for _ in range(rng.randint(2, 4)):
        d.v(f"{fmt_date(rand_date(rng, 2026, 2027), 'iso')} {rand_time(rng, False)}:{rng.randint(10, 59)}", "date_time"); d.t(" ERR upn="); d.v(u.p.work_email, "email")
        d.t(" client="); d.v(ipv4(rng), "ipv4"); d.t(f" code=0x8004{rng.randint(1000, 9999)}\n")
    d.t("\n"); t.mention(d, rng, ("first",)); d.t(": called "); u.mention(d, rng, ("nick", "first")); d.t(" on "); d.v(intl_phone(rng), "phone_number"); d.t(", re-linked account. Closing.\n")
    return "it_ticket", d

def gen_receipt_ocr(rng, P):
    c = ctx(rng, P); e = c.ids[0]; d = Doc(); st, pc, city, ctry = eu_addr(rng, SPLIT)
    d.t("[scanned receipt, OCR]\n"); d.t(rng.choice(["HOTEL ", "RESTAURANT ", "TAXI "])); d.v(rng.choice(P.company).upper(), "company"); d.t("\n"); d.v(st, "street_address"); d.t("\n"); d.v(pc, "postcode"); d.t(" "); d.v(city, "city"); d.t("\n")
    d.t("Tel "); d.v(intl_phone(rng), "phone_number"); d.t("\nVAT no. "); d.v("DE" + "".join(str(rng.randint(0, 9)) for _ in range(9)), "tax_id"); d.t("\n\nGuest: "); e.mention(d, rng, ("upper", "initlast")); d.t("\nDate "); d.v(fmt_date(rand_date(rng, 2026, 2027), "dot"), "date"); d.t("  ")
    d.v(rand_time(rng, False), "time"); d.t("\n")
    for _ in range(rng.randint(2, 5)): d.t(f"{rng.choice(['Zimmer', 'Fruehstueck', 'Minibar', 'Fahrt', 'Menu'])}   EUR {rng.uniform(4, 260):.2f}\n")
    d.t(f"TOTAL EUR {rng.uniform(40, 900):.2f}\nVISA "); d.v("************" + card(rng, False)[-4:], "credit_debit_card"); d.t("  AUTH "); d.t(str(rng.randint(100000, 999999))); d.t("\n\nExpense claim note: "); e.mention(d, rng, ("first",)); d.t(f" — client dinner with "); d.v(c.other, "company"); d.t(", cost centre CC-" + str(rng.randint(1000, 9999)) + ".\n")
    return "expense_report", d

def gen_relocation(rng, P):
    c = ctx(rng, P); e, hr = c.ids[:2]; d = Doc(); flat, city, pc, state = in_addr(rng, SPLIT)
    d.t("Relocation & onboarding — international transfer\n\nDear "); e.mention(d, rng, ("first",)); d.t(",\n\nWelcome to the "); d.v(c.co, "company"); d.t(" Bengaluru office! ")
    d.t("To set up payroll we hold the following, please check:\n\nName as per PAN: "); d.v(e.p.full.upper(), "name"); d.t("\nPAN: "); d.v(pan(rng), "tax_id"); d.t("\nAadhaar: "); d.v(aadhaar(rng), "national_id")
    d.t("\nLocal address: "); d.v(flat, "street_address"); d.t(", "); d.v(city, "city"); d.t(" "); d.v(pc, "postcode"); d.t(", "); d.v(state, "state"); d.t("\nMobile: "); d.v(f"+91 {rng.randint(70000, 99999)} {rng.randint(10000, 99999)}", "phone_number")
    d.t("\nBank: IFSC "); d.v(f"{rng.choice(['HDFC', 'ICIC', 'SBIN', 'UTIB'])}0{rng.randint(100000, 999999)}", "bank_routing_number"); d.t(", a/c "); d.v(acct(rng, 11, 14), "account_number")
    d.t(f"\n\nYour previous UK details (NI "); d.v(nino(rng), "national_id"); d.t(") will be closed by "); hr.mention(d, rng, ("full", "initlast")); d.t(". Your start date in India is "); d.v(*DT(rng, "dmy"))
    d.t(f". The relocation allowance follows policy {trap_code(rng)}.\n\nQuestions → "); hr.mention(d, rng, ("first",)); d.t(" ("); d.v(obfuscated_email(hr.p, c.dom, rng), "email"); d.t(")\n")
    return "offer_letter", d

GENERATORS = [(gen_fwd_thread, 35), (gen_chat_hard, 30), (gen_minutes_hard, 25), (gen_hr_case, 20), (gen_comp_wrapped, 20), (gen_review_narr, 15),
              (gen_ticket_paths, 20), (gen_receipt_ocr, 15), (gen_relocation, 20)]
OCR_TYPES = {"expense_report": 0.02, "comp_table": 0.006}

def build(seed=SEED, prefix="dev_work_hard"):
    rng = random.Random(seed); P = Pools(SPLIT); rows = []
    plan = [g for g, n in GENERATORS for _ in range(n)]; rng.shuffle(plan)
    for i, g in enumerate(plan):
        doc_type, d = g(rng, P); text, spans = d.build()
        if doc_type in OCR_TYPES and rng.random() < 0.7: text = ocr_noise(text, rng, OCR_TYPES[doc_type])
        rows.append({"id": f"{prefix}_{i:04d}", "source": "synthetic_work_hard", "domain": "work",
                     "fmt": "structured" if doc_type in ("comp_table", "it_ticket", "expense_report") else "unstructured", "doc_type": doc_type, "text": text, "spans": spans})
    return rows

if __name__ == "__main__":
    out = os.path.join(ROOT, "data", "eval", "dev_work_hard.jsonl"); rows = build()
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} docs -> {os.path.relpath(out, ROOT)}")
