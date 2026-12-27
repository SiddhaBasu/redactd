"""WORK pack, DEV split: workplace documents colleagues share. Templates + seeded random values, no LLM.

    python data/tools/gen_work.py            -> data/eval/dev_work.jsonl (200 docs, seed 20261218)

Gold policy (also in research/data/DATASHEET.md):
  gold direct   names (name / first_name / last_name when only one part is written), chat handles and logins
                (user_name, without the @), emails, phones, street addresses, employee IDs, SSNs, dates of birth,
                bank account / routing numbers, card numbers (masked ones too), passwords, IPs, MACs, device serials
  gold indirect employer / client / vendor company names, city / state / postcode, a named person's job title
                (occupation), employment status, gender, age, specific calendar dates and clock times (meeting dates
                included: they are dates as the existing sets label them), email timestamps (date_time)
  NOT gold      team and department names, product and project codenames, ticket / case / PO / invoice / cost-centre
                codes, asset tags, meeting-room names, generic roles ("the hiring manager"), salary / bonus / equity
                amounts, ratings, levels, reporting periods (Q3, FY2026, H1), weekday-only and relative dates
The held-out work set is made by a different generator with different templates and the other half of the value
pools; it lives only on claude/research-heldout.
"""
from __future__ import annotations
import json, os, random, sys
from types import SimpleNamespace as NS
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth_common import *  # noqa: F401,F403
from synth_common import ROOT

SEED = 20261218

def context(rng, P):
    co = rng.choice(P.company); dom = company_domain(co, rng)
    people, seen = [], set()
    while len(people) < 7:
        p = Person(rng, P, dom)
        if p.full in seen or p.first in {q.first for q in people} or p.last in {q.last for q in people}: continue
        seen.add(p.full); p.title = rng.choice(TITLES); p.team = rng.choice(TEAMS); people.append(p)
    other = [c for c in P.company if c != co]
    return NS(co=co, dom=dom, people=people, vendor=rng.choice(other), client=rng.choice(other),
              prod=rng.choice(PRODUCTS), team=rng.choice(TEAMS), tkt=f"{rng.choice(['OPS', 'PLAT', 'HR', 'FIN', 'IT', 'MKT'])}-{rng.randint(100, 9999)}")

def N(p): return (p.full, "name")
def F(p): return (p.first, "first_name")
def L(p): return (p.last, "last_name")
def D(rng, y0=2026, y1=2026, style=None):
    dt = rand_date(rng, y0, y1); return (fmt_date(dt, style) if style else any_date(rng, dt), "date")

# ------------------------------------------------------------------ shared sentence bank (dev)
BODY = [
    "Quick update on {prod}: the beta flag is on for {team} and we are tracking issues under {tkt}.",
    "{p2f} and I walked through the numbers this morning; the Q3 forecast still looks tight.",
    "Can we move the review to {date} at {time}? {p3} has a conflict with the {team} planning session.",
    "I spoke with {p3f} at {client} and they want the revised SOW before {date}.",
    "Please loop in {p2} ({p2e}), who owns the vendor contract with {vendor}.",
    "Reminder that expense reports for the offsite are due {date}. Ping {p3f} if your card was declined.",
    "{p2f}, could you share the deck from the {prod} demo? The link in {tkt} is broken.",
    "I'll be out from {date} through {date2}; {p3} ({p3m}) is covering for me.",
    "Heads up: {client} asked for a call with {p2f} and me on {date}. I've put a placeholder at {time}.",
    "The candidate debrief is done. {p3f} will send the written feedback to the hiring manager today.",
    "We agreed to keep the FY2026 headcount flat and revisit after the H2 planning cycle.",
    "If anyone needs the dial-in, it's {phone}, passcode in the calendar invite.",
    "Thanks {p2f} for jumping on {tkt} so quickly last night.",
    "Legal (ask {p3l}) still needs the signed NDA from {vendor} before we can share the data room.",
]

def kw_for(rng, c, a, b, e):
    return dict(prod=c.prod, team=c.team, tkt=c.tkt, client=(c.client, "company"), vendor=(c.vendor, "company"),
                p2=N(b), p2f=F(b), p2e=(b.work_email, "email"), p3=N(e), p3f=F(e), p3l=L(e), p3m=(e.mobile, "phone_number"),
                date=D(rng), date2=D(rng), time=(rand_time(rng), "time"), phone=(us_phone(rng), "phone_number"))

def signature(d, rng, c, p, full=True):
    d.v(p.full, "name").t("\n")
    if rng.random() < 0.8: d.v(p.title, "occupation").t(rng.choice([" | ", ", ", "\n"])).t(p.team + "\n")
    if full:
        d.v(c.co, "company").t("\n")
        d.t(rng.choice(["T: ", "Office: ", "Direct: ", "Tel "])).v(p.phone, "phone_number")
        if rng.random() < 0.6: d.t(rng.choice([" | M: ", "  Mobile: ", "\nCell: "])).v(p.mobile, "phone_number")
        if rng.random() < 0.5: d.t("\n").v(p.work_email, "email")
        d.t("\n")
    if rng.random() < 0.3: d.t("This email and any attachments are confidential and intended solely for the addressee.\n")

def email_message(rng, c, a, recips, cc, when=None, headers=True):
    d = Doc()
    dt = when or rand_date(rng, 2026, 2026)
    if not headers: return email_body(rng, c, a, recips, cc, d), dt
    d.f("From: {n} <{e}>\n", n=N(a), e=(a.work_email, "email"))
    d.t("To: ")
    for i, r in enumerate(recips):
        if i: d.t(", ")
        d.f("{n} <{e}>", n=N(r), e=(r.work_email, "email"))
    d.t("\n")
    if cc:
        d.t("Cc: ")
        for i, r in enumerate(cc):
            if i: d.t("; ")
            d.v(r.work_email, "email")
        d.t("\n")
    d.t("Date: ").v(f"{DOW[dt.weekday()]}, {dt.day} {MONTHS[dt.month - 1][:3]} {dt.year} {rng.randint(7, 19):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d} {rng.choice(['-0700', '-0500', '+0000', '+0100'])}", "date_time").t("\n")
    subj = rng.choice([f"{c.prod} launch checklist", f"{c.tkt}: follow-up", "Q3 headcount plan", f"Offsite logistics ({c.team})",
                       "Vendor renewal", f"Re: {c.prod} pricing review", "Interview loop next week", "FY2026 budget v3"])
    d.t(f"Subject: {subj}\n\n")
    return email_body(rng, c, a, recips, cc, d), dt

def email_body(rng, c, a, recips, cc, d):
    d.t(rng.choice(["Hi ", "Hello ", "Hey ", "Dear ", ""]))
    if len(recips) > 1 and rng.random() < 0.4: d.t("all,\n\n")
    else: d.v(recips[0].first, "first_name").t(",\n\n")
    kw = kw_for(rng, c, a, rng.choice(recips + cc) if cc else recips[0], rng.choice([p for p in c.people if p is not a]))
    for s in rng.sample(BODY, rng.randint(2, 4)):
        d.f(s, **kw); d.t("\n\n" if rng.random() < 0.5 else " ")
    d.t("\n" + rng.choice(["Thanks,", "Best,", "Cheers,", "Regards,", "Thanks!"]) + "\n")
    if rng.random() < 0.3: d.v(a.first, "first_name").t("\n\n")
    signature(d, rng, c, a, full=rng.random() < 0.7)
    return d

def gen_email(rng, P):
    c = context(rng, P); ppl = rng.sample(c.people, 5)
    a, b = ppl[0], ppl[1]
    import datetime as _dt
    d, dt0 = email_message(rng, c, a, [b], ppl[2:2 + rng.randint(0, 2)])
    depth = rng.choice([0, 1, 1, 2])
    prev_sender = b; prev_to = a
    for _ in range(depth):
        dt0 = dt0 - _dt.timedelta(days=rng.randint(0, 4)); dt = dt0
        hdr = rng.choice(["on", "outlook"])
        sub, dt = email_message(rng, c, prev_sender, [prev_to], [], when=dt, headers=hdr != "on")
        d.t("\n")
        if hdr == "on":
            d.t("On ").v(f"{DOW[dt.weekday()]}, {MONTHS[dt.month - 1][:3]} {dt.day}, {dt.year} at {rand_time(rng, True)}", "date_time").t(" ")
            d.f("{n} <{e}> wrote:\n", n=N(prev_sender), e=(prev_sender.work_email, "email"))
            d.embed(sub, "> ")
        else:
            d.t("-----Original Message-----\n"); d.embed(sub, "")
        prev_sender, prev_to = prev_to, prev_sender
    return "email_thread", d

def gen_chat(rng, P):
    c = context(rng, P); ppl = rng.sample(c.people, rng.randint(3, 5)); d = Doc()
    style = rng.choice(["slack", "teams", "export"])
    chan = rng.choice([f"#proj-{c.prod.lower()}", f"#{c.team.lower().replace(' ', '-').replace('&', 'and')}", "#random", "#incident-war-room", "(direct message)"])
    d.t(f"{chan}\n" if style != "teams" else f"Chat: {c.prod} rollout\n")
    if style == "export": d.t("Exported ").v(fmt_date(rand_date(rng, 2026, 2026), "iso"), "date").t("\n")
    d.t("\n")
    lines = [
        "@{h2} can you take a look at {tkt} when you get a sec?", "morning! standup moved to {time}", "{f2} the dashboard numbers look off for {prod}",
        "lmk if you need the creds, I'll DM them", "cc @{h3} since this touches {team}", "pushing the hotfix now, should be live in 10",
        "anyone know who owns the {vendor} account? the renewal is {date}", "thanks @{h2}! :tada:", "my number if the bridge drops: {phone}",
        "{f3} is OOO until {date}, ping me instead", "temporary pw for the staging admin is {pw} — rotate after the demo pls",
        "can someone from {team} review my PR before EOD?", "@{h3} sent you the offer packet for {cand}, confidential", "sounds good",
        "lunch with the {client} folks on {date}?", "dialing in from the {room} room", "+1", "I'll write it up in {tkt}",
    ]
    import datetime as _dt
    t0 = _dt.datetime.combine(rand_date(rng, 2026, 2026), _dt.time(rng.randint(7, 11), rng.randint(0, 59)))
    for _ in range(rng.randint(6, 12)):
        a = rng.choice(ppl); b, e = rng.sample([p for p in ppl if p is not a] + [p for p in c.people if p not in ppl][:1], 2)
        t0 += _dt.timedelta(minutes=rng.randint(1, 95)); hm = t0.strftime("%I:%M %p").lstrip("0")
        if style == "slack":
            d.t("["); d.v(hm, "time"); d.t("] ")
            if rng.random() < 0.5: d.v(a.handle, "user_name")
            else: d.v(a.full, "name")
            d.t(": ")
        elif style == "teams":
            d.v(a.full, "name").t("  "); d.v(f"{t0.month}/{t0.day}/{t0.year} {hm}", "date_time").t("\n")
        else:
            d.v(t0.strftime("%Y-%m-%d %H:%M"), "date_time").t(" <"); d.v(a.handle, "user_name").t("> ")
        cand = rng.choice([p for p in c.people if p not in ppl] or c.people)
        d.f(rng.choice(lines), h2=(b.handle, "user_name"), h3=(e.handle, "user_name"), f2=F(b), f3=F(e), tkt=c.tkt, prod=c.prod, team=c.team,
            vendor=(c.vendor, "company"), client=(c.client, "company"), date=D(rng), time=(rand_time(rng), "time"), phone=(a.mobile, "phone_number"),
            pw=(password(rng), "password"), cand=N(cand), room=rng.choice(ROOMS))
        d.t("\n")
    return "chat_log", d

def gen_meeting(rng, P):
    c = context(rng, P); ppl = rng.sample(c.people, rng.randint(4, 6)); d = Doc()
    d.t(rng.choice(["Meeting notes: ", "Minutes — ", "# "]) + f"{c.prod} {rng.choice(['weekly sync', 'launch readiness', 'retro', 'planning'])}\n")
    d.t("Date: ").v(any_date(rng, rand_date(rng, 2026, 2026)), "date").t("   Time: ").v(rand_time(rng), "time").t("\n")
    d.t(f"Location: {rng.choice(ROOMS)}\n")
    d.t("Attendees: ")
    for i, p in enumerate(ppl[:-1]):
        if i: d.t(", ")
        d.v(p.full, "name")
        if rng.random() < 0.4: d.t(" ("); d.v(p.title, "occupation"); d.t(")")
    d.t("\nApologies: "); d.v(ppl[-1].full, "name"); d.t("\n")
    if rng.random() < 0.5: d.t("Guest: "); g = Person(rng, P, company_domain(c.client, rng)); d.v(g.full, "name").t(" ("); d.v(c.client, "company").t(")\n")
    d.t("\nAgenda\n1. Status of " + c.tkt + "\n2. Risks\n3. AOB\n\nNotes\n")
    notes = ["- {f1} reported the {prod} migration is 80% done; blockers tracked in {tkt}.",
             "- {team} needs sign-off from {n2} before the {date} go-live.",
             "- Discussed {f2}'s proposal to sunset the legacy export; no objections.",
             "- Budget: FY2026 spend is on plan. Q4 numbers to follow.",
             "- {n1} raised that {client} is asking for SSO before renewal.",
             "- Customer escalation from {client}: contact is {ext} ({exte}).",
             "- Next review on {date} at {time}."]
    ext = Person(rng, P, company_domain(c.client, rng))
    kw = dict(f1=F(ppl[0]), f2=F(ppl[1]), n1=N(ppl[2]), n2=N(ppl[1]), prod=c.prod, tkt=c.tkt, team=c.team, client=(c.client, "company"),
              date=D(rng), time=(rand_time(rng), "time"), ext=N(ext), exte=(ext.work_email, "email"))
    for s in rng.sample(notes, rng.randint(3, 6)): d.f(s + "\n", **kw)
    d.t("\nAction items\n")
    for p in rng.sample(ppl[:-1], rng.randint(2, min(4, len(ppl) - 1))):
        d.t(rng.choice(["- [ ] ", "* ", "AI: "]))
        if rng.random() < 0.4: d.v(p.first, "first_name")
        else: d.v(p.full, "name")
        d.t(" to " + rng.choice(["update the runbook", f"close out {c.tkt}", "send notes to the steering group", "book the follow-up",
                                  f"draft the {c.prod} FAQ", "confirm budget with FP&A"]) + " by ")
        d.v(any_date(rng, rand_date(rng, 2026, 2026)), "date").t("\n")
    return "meeting_notes", d

def gen_hr_record(rng, P):
    c = context(rng, P); p = c.people[0]; m = c.people[1]; a = Address(rng, P); d = Doc()
    d.f("{co} — EMPLOYEE RECORD (CONFIDENTIAL)\n\n", co=(c.co, "company"))
    rows = [("Employee ID", (p.emp_id, "employee_id")), ("Legal name", N(p)), ("Preferred name", F(p)),
            ("Date of birth", (fmt_date(p.dob, rng.choice(["us", "iso", "long"])), "date_of_birth")), ("SSN", (p.ssn, "ssn")),
            ("Gender", (rng.choice(["Female", "Male", "Non-binary"]), "gender")), ("Job title", (p.title, "occupation")),
            ("Department", p.team), ("Manager", N(m)), ("Hire date", D(rng, 2015, 2026)),
            ("Employment status", (rng.choice(["Full-time", "Part-time", "Contractor", "On leave"]), "employment_status")),
            ("Work email", (p.work_email, "email")), ("Personal email", (p.personal_email, "email")), ("Mobile", (p.mobile, "phone_number"))]
    rng.shuffle(rows[5:9])
    for k, v in rows:
        d.t(f"{k}: "); d.v(*v) if isinstance(v, tuple) else d.t(v); d.t("\n")
    d.t("Home address: "); put_address(d, a); d.t("\n")
    if rng.random() < 0.7:
        e = Person(rng, P); d.t("Emergency contact: "); d.v(e.full, "name").t(f" ({rng.choice(['spouse', 'partner', 'mother', 'brother', 'friend'])}), "); d.v(e.phone, "phone_number").t("\n")
    if rng.random() < 0.7:
        d.t("Direct deposit: routing "); d.v(aba(rng), "bank_routing_number").t(", account "); d.v(acct(rng), "account_number").t(f" ({rng.choice(['checking', 'savings'])})\n")
    d.t(f"Level: {rng.choice(['L3', 'L4', 'L5', 'IC4', 'M2'])}   Cost centre: CC-{rng.randint(1000, 9999)}   Location code: {rng.choice(['US-REM', 'NYC-02', 'SEA-01'])}\n")
    d.t("Notes: "); d.f(rng.choice(["Relocated from {city} office on {date}.", "Approved for hybrid schedule by {m} on {date}.", "Visa sponsorship not required."]),
                        city=(rng.choice(P.city)[0], "city"), date=D(rng), m=N(m)); d.t("\n")
    return "hr_record", d

def gen_offer(rng, P):
    c = context(rng, P); p = c.people[0]; mgr = c.people[1]; rec = c.people[2]; a = Address(rng, P); d = Doc()
    d.v(c.co, "company").t("\n"); d.v(any_date(rng, rand_date(rng, 2026, 2026)), "date").t("\n\nPRIVATE & CONFIDENTIAL\n")
    d.v(p.full, "name").t("\n"); put_address(d, a, style="lines"); d.t("\n\n")
    d.t("Dear "); d.v(p.first, "first_name").t(",\n\n")
    title = rng.choice(TITLES)
    d.f("We are delighted to offer you the position of {t} on the {team} team at {co}, reporting to {m}. ", t=(title, "occupation"), team=c.team, co=(c.co, "company"), m=N(mgr))
    d.f("Your anticipated start date is {sd}. ", sd=D(rng, 2026, 2027, "long"))
    d.t(f"Your annual base salary will be ${money(rng, 85000, 260000, False)}, paid bi-weekly, and you will be eligible for a target bonus of {rng.choice([10, 12, 15, 20])}% "
        f"and {rng.randint(2, 40) * 500:,} RSUs vesting over four years under the {rng.choice(['2024', '2026'])} Equity Plan.\n\n")
    d.t("This offer is contingent on a background check and on proof of eligibility to work in the United States. ")
    d.f("Please sign and return by {date}. Questions can go to {r} at {re} or {rp}.\n\n", date=D(rng), r=N(rec), re=(rec.work_email, "email"), rp=(rec.phone, "phone_number"))
    d.t("Sincerely,\n\n"); d.v(rec.full, "name").t("\n"); d.v(rec.title, "occupation").t("\n"); d.v(c.co, "company").t("\n\n")
    d.t(f"Offer ID: OFR-2026-{rng.randint(100, 9999):04d}   Req: REQ-{rng.randint(1000, 9999)}\n")
    d.t("Accepted: ______________________   Date: __________\n")
    return "offer_letter", d

def gen_comp(rng, P):
    c = context(rng, P); d = Doc()
    if rng.random() < 0.6:
        d.t(f"# Compensation review FY2026 — {c.team} (export from HRIS, confidential)\n")
        cols = rng.choice([["employee_id", "name", "title", "level", "location", "base_salary", "proposed_base", "bonus_pct", "manager"],
                           ["Emp ID", "Employee", "Job Title", "City", "Current Base", "Merit %", "New Base", "Mgr"]])
        d.t(",".join(cols) + "\n")
        for p in c.people[:rng.randint(4, 7)]:
            mgr = rng.choice([q for q in c.people if q is not p]); base = rng.randint(70, 240) * 1000; pct = rng.choice([0, 2, 3, 3.5, 4, 5, 7])
            vals = {"employee_id": (p.emp_id, "employee_id"), "Emp ID": (p.emp_id, "employee_id"), "name": N(p), "Employee": N(p),
                    "title": (p.title, "occupation"), "Job Title": (p.title, "occupation"), "level": rng.choice(["L3", "L4", "L5", "L6", "M1"]),
                    "location": (rng.choice(P.city)[0], "city"), "City": (rng.choice(P.city)[0], "city"), "base_salary": str(base), "Current Base": str(base),
                    "proposed_base": str(int(base * (1 + pct / 100))), "New Base": str(int(base * (1 + pct / 100))), "bonus_pct": str(rng.choice([10, 15, 20])),
                    "Merit %": str(pct), "manager": N(mgr), "Mgr": N(mgr)}
            for i, col in enumerate(cols):
                if i: d.t(",")
                v = vals[col]
                if isinstance(v, tuple):
                    if "," in v[0]: d.t('"'); d.v(*v); d.t('"')
                    else: d.v(*v)
                else: d.t(v)
            d.t("\n")
        d.t(f"# totals: merit pool {rng.choice([3, 3.5, 4])}% of payroll; budget code FIN-COMP-{rng.randint(10, 99)}\n")
    else:
        p, mgr = c.people[0], c.people[1]; base = rng.randint(80, 230) * 1000; new = int(base * 1.05)
        d.t("Compensation change summary\n\n")
        d.f("Employee: {n} ({id}), {t}\nManager: {m}\nEffective: {date}\n\n", n=N(p), id=(p.emp_id, "employee_id"), t=(p.title, "occupation"), m=N(mgr), date=D(rng))
        d.f(f"{{f}}'s base salary moves from ${base:,} to ${new:,} after the FY2026 merit cycle, with a one-time retention bonus of ${rng.randint(5, 40) * 1000:,} "
            f"payable on {{date}}. {{m}} recommended the adjustment after the market data review for {c.team}; the band for level L{rng.randint(3, 6)} is "
            f"${base - 20000:,}–${base + 45000:,}.\n", f=F(p), m=N(mgr), date=D(rng))
        if rng.random() < 0.5: d.f("Approved by {a} ({at}) on {date}.\n", a=N(c.people[2]), at=(c.people[2].title, "occupation"), date=D(rng))
    return "comp_table", d

def gen_review(rng, P):
    c = context(rng, P); p, mgr, peer = c.people[0], c.people[1], c.people[2]; d = Doc()
    d.t(f"Performance review — {rng.choice(['FY2026 H1', 'FY2026 mid-year', 'Annual 2026'])}\n\n")
    d.f("Employee: {n}\nEmployee ID: {id}\nRole: {t}\nReviewer: {m}\nReview meeting: {date}\n\n", n=N(p), id=(p.emp_id, "employee_id"), t=(p.title, "occupation"), m=N(mgr), date=D(rng))
    d.t(f"Overall rating: {rng.choice(['Exceeds expectations', 'Meets expectations', 'Strong', 'Needs improvement'])} (4/5)\n\nStrengths\n")
    d.f("{f} led the {prod} migration end to end and kept {team} unblocked. Peer feedback from {pf} highlights clear written updates "
        "and calm incident handling during {tkt}.\n\n", f=F(p), prod=c.prod, team=c.team, pf=F(peer), tkt=c.tkt)
    d.t("Growth areas\n")
    d.f("Delegate more: {f} took on the {client} escalation personally instead of routing it to the on-call. "
        "Work with {m2} on stakeholder updates for the Q4 roadmap.\n\n", f=F(p), client=(c.client, "company"), m2=N(peer))
    if rng.random() < 0.4: d.f("Note: {f} was on medical leave from {d1} to {d2}; goals were prorated.\n\n", f=F(p), d1=D(rng), d2=D(rng))
    d.t("Goals for next period\n- Ship " + c.prod + " v2 to GA\n- Mentor one new hire\n- Reduce P1 incidents by 30%\n\n")
    d.f("Signed: {m}, {date}\n", m=N(mgr), date=D(rng))
    return "perf_review", d

def gen_orgchart(rng, P):
    c = context(rng, P); d = Doc(); ppl = c.people
    d.f("{co} — {team} org chart (as of {date})\n\n", co=(c.co, "company"), team=c.team, date=D(rng))
    style = rng.choice(["tree", "table"])
    if style == "tree":
        d.v(ppl[0].full, "name").t(" — "); d.v(ppl[0].title, "occupation").t("\n")
        for i, p in enumerate(ppl[1:4]):
            d.t("├── " if i < 2 else "└── "); d.v(p.full, "name").t(" — "); d.v(p.title, "occupation")
            if rng.random() < 0.5: d.t(" <"); d.v(p.work_email, "email"); d.t(">")
            d.t("\n")
            if i == 0:
                for q in ppl[4:]:
                    d.t("│   ├── "); d.v(q.full, "name").t(" — "); d.v(q.title, "occupation").t(f" ({rng.choice(TEAMS)})\n")
        d.t(f"\nOpen roles: 2 (REQ-{rng.randint(1000, 9999)}, REQ-{rng.randint(1000, 9999)}) — hiring manager to confirm.\n")
    else:
        d.t("| Name | Title | Reports to | Location | Ext |\n|---|---|---|---|---|\n")
        for p in ppl:
            boss = ppl[0] if p is not ppl[0] else None
            d.t("| "); d.v(p.full, "name").t(" | "); d.v(p.title, "occupation").t(" | ")
            d.v(boss.full, "name") if boss else d.t("—"); d.t(" | "); d.v(rng.choice(P.city)[0], "city").t(" | ")
            d.t(f"x{rng.randint(2000, 7999)} |\n")
    return "org_chart", d

def gen_ticket(rng, P):
    c = context(rng, P); p, tech = c.people[0], c.people[1]; d = Doc()
    num = f"INC{rng.randint(1000000, 9999999)}"
    d.t(f"Ticket {num} — {rng.choice(['Laptop will not boot', 'VPN access request', 'Password reset', 'New hire equipment', 'Phishing report'])}\n")
    d.t(f"Priority: P{rng.randint(2, 4)}   Queue: {rng.choice(['Service Desk', 'EUC', 'SecOps'])}   Status: {rng.choice(['Open', 'In progress', 'Resolved'])}\n")
    d.t("Opened: "); d.v(fmt_date(rand_date(rng, 2026, 2026), "iso") + " " + rand_time(rng, False), "date_time").t("\n")
    d.f("Requester: {n} ({e}), ext. {x}\nLogin: {u}\n", n=N(p), e=(p.work_email, "email"), x=str(rng.randint(2000, 7999)), u=(p.handle, "user_name"))
    d.f("Assignee: {t}\n\n", t=N(tech))
    d.t("Device: " + rng.choice(["MacBook Pro 14", "ThinkPad X1 Carbon", "Dell Latitude 7440"]) + "  S/N ")
    d.v(serial(rng), "device_identifier").t(f"  Asset tag: AT-{rng.randint(1000, 99999):05d}\n")
    d.t("IP: "); d.v(ipv4(rng), "ipv4").t("   MAC: "); d.v(mac(rng), "mac_address").t("\n\n")
    d.t("Description:\n")
    d.f(rng.choice(["User reports the machine hangs at the logo after the {prod} agent update. Tried safe mode. Call back on {m}.",
                    "Needs VPN for the {client} engagement starting {date}. Manager approval from {mg} attached.",
                    "Locked out after travel. Reset done; temporary password {pw} given by phone, must change at next login.",
                    "Forwarded suspicious email impersonating {mg} asking for gift cards. Sender spoofed our domain."]),
        prod=c.prod, m=(p.mobile, "phone_number"), client=(c.client, "company"), date=D(rng), mg=N(c.people[2]), pw=(password(rng), "password"))
    d.t("\n\nWork notes:\n")
    d.t("["); d.v(rand_time(rng, False), "time"); d.t("] "); d.v(tech.first, "first_name"); d.t(f": linked to problem PRB{rng.randint(10000, 99999)}; KB article KB00{rng.randint(1000, 9999)} applied.\n")
    return "it_ticket", d

def gen_expense(rng, P):
    c = context(rng, P); p, appr = c.people[0], c.people[1]; d = Doc()
    d.t(f"EXPENSE REPORT  ER-{rng.randint(10000, 99999)}\n")
    d.f("Employee: {n}   ID: {id}\nCost centre: CC-{cc}   Project: {prod}\nTrip: {city} client visit ({client})\n",
        n=N(p), id=(p.emp_id, "employee_id"), cc=str(rng.randint(1000, 9999)), prod=c.prod, city=(rng.choice(P.city)[0], "city"), client=(c.client, "company"))
    last4 = card(rng, False)[-4:]
    d.t("Corporate card: "); d.v(rng.choice([f"**** {last4}", f"XXXX-XXXX-XXXX-{last4}", f"****{last4}"]), "credit_debit_card").t("\n\n")
    d.t("Date        | Category      | Description                    | Amount\n")
    total = 0
    for _ in range(rng.randint(3, 7)):
        amt = round(rng.uniform(8, 640), 2); total += amt
        d.v(fmt_date(rand_date(rng, 2026, 2026), "iso"), "date")
        cat, desc = rng.choice([("Airfare", "economy, return"), ("Hotel", f"{rng.randint(1, 4)} nights"), ("Meals", "team dinner (4 ppl)"), ("Meals", "client lunch"),
                                ("Taxi", "airport transfer"), ("Mileage", f"{rng.randint(20, 300)} mi @ $0.70"), ("Conference", "registration fee")])
        d.t(f"  | {cat:<13} | {desc:<30} | ${amt:,.2f}\n")
    d.t(f"Total: ${total:,.2f}\n\n")
    if rng.random() < 0.6: d.t("Reimburse to account "); d.v(f"xxxxxx{acct(rng, 4, 4)}", "account_number").t("\n")
    d.f("Approved by: {a} on {date}\n", a=N(appr), date=D(rng))
    d.t("Policy note: meals over $75/person need VP approval.\n")
    return "expense_report", d

GENERATORS = [(gen_email, 40), (gen_chat, 30), (gen_meeting, 22), (gen_hr_record, 18), (gen_offer, 14), (gen_comp, 18),
              (gen_review, 16), (gen_orgchart, 12), (gen_ticket, 16), (gen_expense, 14)]

def build(seed=SEED, split="dev", prefix="dev_work"):
    rng = random.Random(seed); P = Pools(split); rows = []
    plan = [g for g, n in GENERATORS for _ in range(n)]; rng.shuffle(plan)
    for i, g in enumerate(plan):
        doc_type, d = g(rng, P); text, spans = d.build()
        rows.append({"id": f"{prefix}_{i:04d}", "source": "synthetic_work", "domain": "work", "fmt": "structured" if doc_type in
                     ("hr_record", "comp_table", "org_chart", "it_ticket", "expense_report") else "unstructured",
                     "doc_type": doc_type, "text": text, "spans": spans})
    return rows

if __name__ == "__main__":
    out = os.path.join(ROOT, "data", "eval", "dev_work.jsonl")
    rows = build()
    with open(out, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(rows)} docs -> {os.path.relpath(out, ROOT)}")
