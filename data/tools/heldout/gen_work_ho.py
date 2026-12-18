"""WORK pack, HELD-OUT split. Lives ONLY on claude/research-heldout. Never merge, never tune on it.

    python data/tools/heldout/gen_work_ho.py      -> data/eval/heldout_work.jsonl (200 docs, seed 7310442)

Separate generator from data/tools/gen_work.py: different templates and layouts (Outlook / forwarded mail, WhatsApp
and Teams exports, Zoom transcripts, UK HR forms, employment verification letters, 360 reviews, Jira tickets,
mileage claims ...) and the other half of every value pool in synth_common (no dev first name, surname, company,
street or city appears). Same gold policy as the dev set (see research/data/DATASHEET.md).
"""
from __future__ import annotations
import datetime as dt, json, os, random, sys
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from synth_common import *  # noqa: F401,F403
from synth_common import ROOT

SEED = 7310442
PROJ = ["Project Kestrel", "Bluebird", "Orion rebuild", "Saffron", "Tidepool", "Northstar", "Granite", "Wayfinder"]
DEPTS = ["Finance Systems", "Field Sales EMEA", "Clinical Ops", "Warehouse Automation", "Internal Audit", "Developer Relations",
         "Customer Support Tier 2", "Corporate Development", "Benefits", "Site Reliability"]
JOBS = ["Lead Accountant", "Solutions Architect", "Warehouse Supervisor", "Paralegal", "Data Analyst", "Chief of Staff",
        "Technical Writer", "Benefits Administrator", "Regional Sales Manager", "QA Engineer", "Internal Auditor",
        "Site Reliability Engineer", "People Partner", "Procurement Lead", "Executive Assistant", "Business Analyst"]

def ctx(rng, P):
    co = rng.choice(P.company); dom = company_domain(co, rng); ppl = []; firsts = set(); lasts = set()
    while len(ppl) < 7:
        p = Person(rng, P, dom)
        if p.first in firsts or p.last in lasts: continue
        firsts.add(p.first); lasts.add(p.last); p.job = rng.choice(JOBS); ppl.append(p)
    others = [c for c in P.company if c != co]
    return NS(co=co, dom=dom, ppl=ppl, partner=rng.choice(others), proj=rng.choice(PROJ), dept=rng.choice(DEPTS),
              key=f"{rng.choice(['FINSYS', 'WMS', 'SUP', 'AUD'])}-{rng.randint(10, 4999)}")

def N(p): return (p.full, "name")
def F(p): return (p.first, "first_name")
def DD(rng, style=None):
    x = rand_date(rng, 2026, 2027); return (fmt_date(x, style) if style else any_date(rng, x), "date")

LINES = [
    "Following up on {key} — {f2} confirmed the {proj} cut-over is still planned for {date}.",
    "{n3} asked me to share the draft with you before it goes to {partner}.",
    "Can you send {n3} the signed copy? Their direct line is {ph}.",
    "As discussed, the audit sample covers {dept} only; FY27 budgets are out of scope.",
    "I've copied {f2} who will handle the purchase order on our side.",
    "Please don't forward this outside the team; it includes salary information for {n3}.",
    "The workshop with {partner} is booked for {date} from {time}.",
    "{f2} is your point of contact while I'm on parental leave.",
    "Version 4 of the policy is attached. Comments by {date} please.",
    "Note the new building access hours start next Monday.",
]

def gen_outlook(rng, P):
    c = ctx(rng, P); a, b, e, x = rng.sample(c.ppl, 4); d = Doc()
    when = dt.datetime.combine(rand_date(rng, 2026, 2027), dt.time(rng.randint(7, 19), rng.randint(0, 59)))
    if rng.random() < 0.5:
        d.t("---------- Forwarded message ---------\n"); d.f("From: {n} <{e}>\n", n=N(x), e=(x.work_email, "email"))
        d.t("Date: "); d.v(f"{when.strftime('%a')}, {when.strftime('%b')} {when.day}, {when.year} at {when.strftime('%I:%M %p').lstrip('0')}", "date_time"); d.t("\n")
        d.t(f"Subject: {c.key} {rng.choice(['contract redlines', 'audit sample', 'access review'])}\nTo: "); d.v(a.full, "name"); d.t(" <"); d.v(a.work_email, "email"); d.t(">\n\n")
    else:
        d.t("From: "); d.v(a.full, "name"); d.t("\nSent: "); d.v(f"{when.strftime('%A')}, {when.strftime('%B')} {when.day}, {when.year} {when.strftime('%I:%M %p').lstrip('0')}", "date_time")
        d.t("\nTo: "); d.v(b.full, "name"); d.t("; "); d.v(e.full, "name"); d.t("\nCc: "); d.v(x.work_email, "email")
        d.t(f"\nSubject: RE: {c.proj} — {rng.choice(['next steps', 'timeline', 'sign-off'])}\n\n")
    d.v(b.first, "first_name"); d.t(rng.choice([" – ", ", ", "\n\n"]))
    kw = dict(key=c.key, f2=F(e), proj=c.proj, date=DD(rng), n3=N(x), partner=(c.partner, "company"), ph=(x.phone, "phone_number"), dept=c.dept, time=(rand_time(rng), "time"))
    for s in rng.sample(LINES, rng.randint(2, 4)): d.f(s + " ", **kw)
    d.t("\n\nKind regards\n--\n"); d.v(a.full, "name"); d.t(" | "); d.v(a.job, "occupation"); d.t(" | "); d.v(c.co, "company"); d.t("\n")
    d.v(a.mobile, "phone_number"); d.t(" | "); d.v(a.work_email, "email"); d.t("\n")
    if rng.random() < 0.5: d.t("Get Outlook for iOS\n")
    if rng.random() < 0.4:
        d.t("\n________________________________\nFrom: "); d.v(b.full, "name"); d.t("\nSent: "); d.v(fmt_date(rand_date(rng, 2026, 2027), "us") + " " + rand_time(rng, True), "date_time")
        d.t("\nTo: "); d.v(a.full, "name"); d.t("\n\nThanks — can you check whether "); d.v(e.first, "first_name"); d.t(f" has the latest version of the {c.proj} plan? I'm on mobile ")
        d.v(b.mobile, "phone_number"); d.t(" if easier.\n")
    return "email_thread", d

def gen_whatsapp(rng, P):
    c = ctx(rng, P); ppl = rng.sample(c.ppl, rng.randint(3, 5)); d = Doc(); style = rng.choice(["wa", "teams", "discord"])
    t = dt.datetime.combine(rand_date(rng, 2026, 2027), dt.time(rng.randint(6, 10), rng.randint(0, 59)))
    if style == "teams": d.t(f"Microsoft Teams chat export — {c.dept}\n\n")
    if style == "wa": d.t(f"{c.proj} core team 🔒\n")
    msgs = ["running 10 min late, train stuck at {city}", "@{h} did the payroll file go out?", "yes sent to {partner} at {time}",
            "{f} pls call me {ph}", "the wifi password for the offsite is on the whiteboard, not posting here", "who has the {key} logs?",
            "new hire {n} starts {date}, laptop not ordered yet", "👍", "ok", "my personal email is {pe} if teams is down",
            "reminder: no customer data in this chat", "@{h} your desk booking for {date} got cancelled", "lol same"]
    for _ in range(rng.randint(7, 13)):
        a = rng.choice(ppl); b = rng.choice([p for p in ppl if p is not a]); nh = rng.choice([p for p in c.ppl if p not in ppl])
        t += dt.timedelta(minutes=rng.randint(1, 40))
        if style == "wa": d.t("["); d.v(t.strftime("%d/%m/%Y, %H:%M:%S"), "date_time"); d.t("] "); d.v(a.full, "name"); d.t(": ")
        elif style == "teams": d.t("["); d.v(t.strftime("%d/%m/%Y %H:%M"), "date_time"); d.t("] "); d.v(a.full, "name"); d.t(" ("); d.v(a.work_email, "email"); d.t("): ")
        else: d.v(a.handle, "user_name"); d.t(" — Today at "); d.v(t.strftime("%I:%M %p").lstrip("0"), "time"); d.t("\n")
        d.f(rng.choice(msgs), city=(rng.choice(P.city)[0], "city"), h=(b.handle, "user_name"), partner=(c.partner, "company"), time=(rand_time(rng), "time"),
            f=F(b), ph=(a.mobile, "phone_number"), key=c.key, n=N(nh), date=DD(rng), pe=(a.personal_email, "email"))
        d.t("\n")
    return "chat_log", d

def gen_transcript(rng, P):
    c = ctx(rng, P); ppl = rng.sample(c.ppl, 4); d = Doc()
    d.t(f"## {c.dept} — {rng.choice(['quarterly business review', 'incident postmortem', 'hiring committee', 'budget check-in'])}\n\n**When:** ")
    d.v(fmt_date(rand_date(rng, 2026, 2027), "dmy"), "date"); d.t(", "); d.v(rand_time(rng, False), "time"); d.t(" UTC\n**Present:** ")
    for i, p in enumerate(ppl):
        if i: d.t(" · ")
        d.v(p.full, "name")
    d.t("\n**Recording:** auto-transcribed by Zoom (edited)\n\n")
    say = ["We're behind on {key}, mostly because the {partner} API keeps timing out.", "I can own that. I'll sync with {f} tomorrow.",
           "For the record, the hire we discussed is {n}, offer goes out {date}.", "Let's not put numbers for individuals in the notes.",
           "Agree. {f}, can you take the action on the vendor review?", "My mic was off, sorry — yes, approved.", "Escalate to {n} if it slips again."]
    s = rng.randint(30, 300)
    for _ in range(rng.randint(5, 9)):
        a = rng.choice(ppl); o = rng.choice([p for p in ppl if p is not a]); s += rng.randint(15, 240)
        d.t(f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d} ")
        if rng.random() < 0.6: d.v(a.full, "name")
        else: d.v(a.first, "first_name")
        d.t(": "); d.f(rng.choice(say), key=c.key, partner=(c.partner, "company"), f=F(o), n=N(rng.choice(c.ppl[4:])), date=DD(rng)); d.t("\n")
    d.t("\n| Owner | Task | Due |\n|---|---|---|\n")
    for p in rng.sample(ppl, 2):
        d.t("| "); d.v(p.first, "first_name"); d.t(f" | {rng.choice(['vendor review', 'write postmortem', 'update forecast', 'schedule panel'])} | "); d.v(fmt_date(rand_date(rng, 2026, 2027), "iso"), "date"); d.t(" |\n")
    return "meeting_notes", d

def gen_uk_hr(rng, P):
    c = ctx(rng, P); p = c.ppl[0]; d = Doc(); city, pc = rng.choice(P.uk_city)
    d.t("NEW STARTER FORM\n"); d.v(c.co, "company"); d.t(" Ltd — People Team\n\n")
    d.t("Surname: "); d.v(p.last, "last_name"); d.t("\nGiven name(s): "); d.v(p.first, "first_name"); d.t("\nTitle: Mx/Ms/Mr (delete as appropriate)\n")
    d.t("D.O.B.: "); d.v(fmt_date(p.dob, "eu"), "date_of_birth"); d.t("   Age at start: "); d.v(str(2026 - p.dob.year), "age"); d.t("\n")
    nino = f"{rng.choice('ABCEGHJKLMNOPRSTWXYZ')}{rng.choice('ABCEGHJKLMNPRSTWXYZ')} {rng.randint(10, 99)} {rng.randint(10, 99)} {rng.randint(10, 99)} {rng.choice('ABCD')}"
    d.t("National Insurance no.: "); d.v(nino, "national_id"); d.t("\n")
    d.t("Address: "); d.v(f"{rng.randint(1, 220)} {rng.choice(P.street)}", "street_address"); d.t(", "); d.v(city, "city"); d.t(" "); d.v(pc, "postcode"); d.t("\n")
    d.t("Tel (home): "); d.v(uk_phone(rng), "phone_number"); d.t("   Personal e-mail: "); d.v(p.personal_email, "email"); d.t("\n\n")
    d.t("Role: "); d.v(p.job, "occupation"); d.t(f"   Team: {c.dept}   Grade: {rng.choice(['B2', 'C1', 'C3', 'D1'])}\n")
    d.t("Line manager: "); d.v(c.ppl[1].full, "name"); d.t("   Start date: "); d.v(fmt_date(rand_date(rng, 2026, 2027), "eu"), "date"); d.t("\n")
    d.t("Contract: "); d.v(rng.choice(["Permanent, full time", "Fixed term, part time", "Permanent, part time"]), "employment_status"); d.t("\n\nBank details for salary\n")
    d.t("Account name: "); d.v(p.full, "name"); d.t("\nSort code: "); d.v(f"{rng.randint(10, 99)}-{rng.randint(10, 99)}-{rng.randint(10, 99)}", "bank_routing_number")
    d.t("   Account no.: "); d.v(f"{rng.randint(10**7, 10**8 - 1)}", "account_number"); d.t("\n\nNext of kin: "); k = Person(rng, P); d.v(k.full, "name"); d.t(", "); d.v(uk_phone(rng), "phone_number")
    d.t("\nRight-to-work check: passport no. "); d.v(passport(rng), "passport_number"); d.t(" seen by "); d.v(c.ppl[2].full, "name"); d.t(" on "); d.v(fmt_date(rand_date(rng, 2026, 2027), "eu"), "date")
    d.t(f"\nEquality monitoring (optional): ethnicity "); d.v(rng.choice(["White British", "Black African", "Indian", "Mixed", "Chinese"]), "race_ethnicity")
    d.t("; disability: prefer not to say\n")
    return "hr_record", d

def gen_verification(rng, P):
    c = ctx(rng, P); p, hr = c.ppl[0], c.ppl[1]; d = Doc(); lender = rng.choice([x for x in P.company if x != c.co])
    d.t("EMPLOYMENT VERIFICATION LETTER\n\n"); d.v(fmt_date(rand_date(rng, 2026, 2027), "long"), "date"); d.t("\n\nTo: Underwriting, "); d.v(lender, "company"); d.t("\nRe: ")
    d.v(p.full, "name"); d.t(" (employee no. "); d.v(p.emp_id, "employee_id"); d.t(")\n\nTo whom it may concern,\n\nThis letter confirms that ")
    d.v(p.full, "name"); d.t(" has been employed by "); d.v(c.co, "company"); d.t(" since "); d.v(fmt_date(rand_date(rng, 2012, 2025), "long"), "date")
    d.t(" and currently holds the position of "); d.v(p.job, "occupation"); d.t(f". Their current annual salary is ${money(rng, 60000, 210000, False)} and employment status is ")
    d.v(rng.choice(["full-time", "part-time"]), "employment_status"); d.t(".\n\nThe last four digits of the employee's SSN on file are "); d.v(p.ssn[-4:], "ssn")
    d.t(". This information is provided at the employee's written request and should be kept confidential.\n\nFor verification call "); d.v(hr.phone, "phone_number")
    d.t(" or write to "); d.v(hr.work_email, "email"); d.t(".\n\nSincerely,\n"); d.v(hr.full, "name"); d.t("\n"); d.v(hr.job, "occupation"); d.t(", People Operations\n")
    return "offer_letter", d

def gen_comp_tsv(rng, P):
    c = ctx(rng, P); d = Doc()
    if rng.random() < 0.5:
        d.t(f"| Employee | Grade | Base (GBP) | Bonus | Car allowance | Line manager |\n|---|---|---:|---:|---:|---|\n")
        for p in c.ppl[:rng.randint(4, 7)]:
            d.t("| "); d.v(p.full, "name"); d.t(f" | {rng.choice(['B2', 'C1', 'C3', 'D1'])} | {rng.randint(35, 140) * 1000:,} | {rng.choice(['5%', '10%', '—'])} | {rng.choice(['4,800', '0', '6,000'])} | ")
            d.v(rng.choice([q for q in c.ppl if q is not p]).full, "name"); d.t(" |\n")
        d.t("\n_Source: payroll extract, run "); d.v(fmt_date(rand_date(rng, 2026, 2027), "dmy"), "date"); d.t(". Not for distribution._\n")
    else:
        d.t("staff_no\tsurname\tforename\tjob_title\tsite\tannual_salary\tpension_pct\tni_number\n")
        for p in c.ppl[:rng.randint(4, 7)]:
            d.v(p.emp_id, "employee_id"); d.t("\t"); d.v(p.last, "last_name"); d.t("\t"); d.v(p.first, "first_name"); d.t("\t"); d.v(p.job, "occupation"); d.t("\t")
            d.v(rng.choice(P.uk_city)[0], "city"); d.t(f"\t{rng.randint(28, 150) * 1000}\t{rng.choice([3, 5, 8])}\t")
            d.v(f"{rng.choice('ABCEGHJKLMNPRSTWXYZ')}{rng.choice('ABCEGHJKLMNPRSTWXYZ')}{rng.randint(100000, 999999)}{rng.choice('ABCD')}", "national_id"); d.t("\n")
    return "comp_table", d

def gen_360(rng, P):
    c = ctx(rng, P); p = c.ppl[0]; d = Doc()
    d.t("360° FEEDBACK SUMMARY — CONFIDENTIAL\nSubject: "); d.v(p.full, "name"); d.t(", "); d.v(p.job, "occupation"); d.t("\nCycle: H2 calibration   Raters: 6 (2 peers, 3 reports, 1 manager)\n\n")
    qs = [("What should they keep doing?", "Clear owner on {proj}; {f} unblocks people fast. One rater mentioned the way {f} handled the {partner} outage."),
          ("What should they start doing?", "Writing decisions down. The {key} decision was only in a call with {n}."),
          ("What should they stop doing?", "Scheduling 7am meetings — several reports are in {city}."),
          ("Anything else?", "{f} covered for {n} during their sick leave from {date} to {date2} without complaint.")]
    for q, a in qs:
        d.t(f"Q: {q}\nA: "); d.f(a, proj=c.proj, f=F(p), partner=(c.partner, "company"), key=c.key, n=N(rng.choice(c.ppl[1:])), city=(rng.choice(P.city)[0], "city"), date=DD(rng), date2=DD(rng)); d.t("\n\n")
    d.t("Calibrated rating: 3 — Solid performer. Promotion readiness: 12–18 months.\nHR partner: "); d.v(c.ppl[2].full, "name"); d.t("\n")
    return "perf_review", d

def gen_org_yaml(rng, P):
    c = ctx(rng, P); d = Doc(); ppl = c.ppl
    d.t(f"# org.yaml — generated from HRIS, {c.dept}\norg: "); d.v(c.co, "company"); d.t("\nhead:\n  name: "); d.v(ppl[0].full, "name"); d.t("\n  title: "); d.v(ppl[0].job, "occupation")
    d.t("\n  email: "); d.v(ppl[0].work_email, "email"); d.t("\n  reports:\n")
    for p in ppl[1:]:
        d.t("    - name: "); d.v(p.full, "name"); d.t("\n      title: "); d.v(p.job, "occupation"); d.t(f"\n      location: "); d.v(rng.choice(P.city)[0], "city")
        d.t(f"\n      cost_center: {rng.randint(4000, 4999)}\n      user: "); d.v(p.handle, "user_name"); d.t("\n")
    return "org_chart", d

def gen_jira(rng, P):
    c = ctx(rng, P); r, a = c.ppl[0], c.ppl[1]; d = Doc()
    d.t(f"[{c.key}] {rng.choice(['MFA reset after phone replacement', 'Shared mailbox access', 'SSO login loop', 'Lost badge'])}\n")
    d.t(f"Type: Service request   Priority: {rng.choice(['Medium', 'High'])}   Labels: access, {c.dept.lower().replace(' ', '-')}\n")
    d.t("Reporter: "); d.v(r.full, "name"); d.t(" ("); d.v(r.handle, "user_name"); d.t(")\nAssignee: "); d.v(a.full, "name"); d.t("\nCreated: "); d.v(fmt_date(rand_date(rng, 2026, 2027), "dmy") + " " + rand_time(rng, False), "date_time"); d.t("\n\n")
    d.t("Environment: Windows 11, hostname WKS-"); d.t(f"{rng.randint(1000, 9999)}, IPv6 "); d.v(ipv6(rng), "ipv6"); d.t("\n\n")
    d.t("Description:\nUser cannot log in since replacing their phone. Verified identity via callback to "); d.v(r.mobile, "phone_number")
    d.t(" and employee ID "); d.v(r.emp_id, "employee_id"); d.t(".\n\nLog excerpt:\n")
    for _ in range(rng.randint(2, 4)):
        d.v(f"{fmt_date(rand_date(rng, 2026, 2027), 'iso')}T{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}Z", "date_time")
        d.t(f" auth.{rng.choice(['WARN', 'ERROR'])} user="); d.v(r.handle, "user_name"); d.t(" src="); d.v(ipv4(rng), "ipv4"); d.t(f" result={rng.choice(['MFA_TIMEOUT', 'INVALID_TOKEN', 'LOCKED'])}\n")
    d.t("\nComment ("); d.v(a.first, "first_name"); d.t("): reset complete, recovery code sent to "); d.v(r.personal_email, "email"); d.t(".\n")
    return "it_ticket", d

def gen_mileage(rng, P):
    c = ctx(rng, P); p, m = c.ppl[0], c.ppl[1]; d = Doc(); a = Address(rng, P)
    d.t("MILEAGE & TRAVEL CLAIM\nClaimant: "); d.v(p.full, "name"); d.t("   Payroll no.: "); d.v(p.emp_id, "employee_id"); d.t(f"\nDepartment: {c.dept}\n")
    d.t("Home address (start point): "); put_address(d, a); d.t("\nVehicle reg: "); d.v(plate(rng), "license_plate"); d.t(f"   Engine: {rng.choice(['petrol', 'hybrid', 'EV'])}\n\n")
    d.t("Date       From → To                                Miles   Purpose\n")
    for _ in range(rng.randint(3, 6)):
        d.v(fmt_date(rand_date(rng, 2026, 2027), "us"), "date"); d.t("  Home → "); d.v(rng.choice(P.city)[0], "city"); d.t(f" (client site)  {rng.randint(8, 240):>5}   {rng.choice(['site audit', 'client workshop', 'training', 'stock count'])}\n")
    d.t(f"\nRate: $0.70/mi   Parking receipts: {rng.randint(0, 4)}\nI confirm these journeys were made on company business. Signed: "); d.v(p.first, "first_name"); d.t(" "); d.v(p.last, "last_name")
    d.t("\nAuthorised: "); d.v(m.full, "name"); d.t(", "); d.v(m.job, "occupation"); d.t("\n")
    return "expense_report", d

GENERATORS = [(gen_outlook, 40), (gen_whatsapp, 30), (gen_transcript, 22), (gen_uk_hr, 18), (gen_verification, 14), (gen_comp_tsv, 18),
              (gen_360, 16), (gen_org_yaml, 12), (gen_jira, 16), (gen_mileage, 14)]

def build(seed=SEED):
    rng = random.Random(seed); P = Pools("heldout"); rows = []
    plan = [g for g, n in GENERATORS for _ in range(n)]; rng.shuffle(plan)
    for i, g in enumerate(plan):
        doc_type, d = g(rng, P); text, spans = d.build()
        rows.append({"id": f"heldout_work_{i:04d}", "source": "synthetic_work_heldout", "domain": "work",
                     "fmt": "structured" if doc_type in ("hr_record", "comp_table", "org_chart", "it_ticket", "expense_report") else "unstructured",
                     "doc_type": doc_type, "text": text, "spans": spans})
    return rows

if __name__ == "__main__":
    out = os.path.join(ROOT, "data", "eval", "heldout_work.jsonl"); rows = build()
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} docs -> {os.path.relpath(out, ROOT)}")
