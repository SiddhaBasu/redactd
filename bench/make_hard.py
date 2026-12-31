"""R8: made-up examples of the difficult kinds (meaning and context, not a fixed shape), and ordinary sentences that
must be left alone.

    python bench/make_hard.py     data/processed/train_distill_control.jsonl  (the distillation data as it is)
                                  data/processed/train_distill_hard.jsonl     (the same plus the examples)
                                  data/eval/dev_hard_types.jsonl              (test: other wording, names and values)

In a template, [LABEL:text] marks a span with a fine label from redactd/coarse.py; {slot} is filled at random.
The test sentences are written by the same author as the training ones, so they show whether the model learnt the
idea beyond the exact wording, not how it does on other people's text.
"""
import json, os, random, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, ".."); sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
from redactd.coarse import COARSE
from taxonomy import tier

W = "zero one two three four five six seven eight nine".split()

def slots(split, rng):
    pick = lambda a, b: rng.choice(a if split == "train" else b)
    say = lambda n: " ".join(rng.choice([W[d], W[d], "oh"] if d == 0 else [W[d]]) for d in (rng.randrange(10) for _ in range(n)))
    return {
        "name": pick(["Maria", "Tom", "Aisha", "Kenji", "Lucy", "Omar", "Grace", "Will", "Hope", "Mark", "Sofia", "Raj"],
                     ["Elena", "Devon", "Priya", "Marcus", "Ines", "Joy", "Frank", "Amir", "Rose", "Chidi"]),
        "user": pick(["sam.ortiz", "lkim", "r_baker", "nina22", "p.dubois"], ["k.alvarez", "mchen7", "t_owens", "hana.s"]),
        "domain": pick(["gmail", "outlook", "yahoo", "proton"], ["icloud", "fastmail", "hotmail"]),
        "tld": pick(["com", "org", "net"], ["com", "co dot uk", "io"]),
        "phone": f"{say(3)}, {say(4)}",
        "account": say(rng.randrange(6, 10)),
        "condition": pick(["chemo", "dialysis", "insulin", "physio", "therapy", "the IVF rounds", "her inhaler", "rehab"],
                          ["radiation", "antidepressants", "the biopsy", "prenatal scans", "his hearing aids", "sobriety meetings"]),
        "place_of_worship": pick(["mosque", "church", "synagogue", "temple"], ["gurdwara", "parish", "shul", "Friday prayers"]),
        "password": pick(["Sunshine42!", "Tr0ub4dor&3", "bluebird#77", "Winter2026$", "qwerty!99"],
                         ["Maple_river9", "c0ffee-Cup!", "Zebra*2201", "letmein#2027"]),
        "pay": f"{rng.randrange(38, 240)}{rng.choice(['k', ',000', ',500'])}",
        "role": pick(["female welder", "left-handed surgeon", "deaf electrician", "Somali translator", "pregnant foreman", "retired Marine"],
                     ["male midwife", "blind paralegal", "Deaf sous-chef", "Sikh crane operator", "nonbinary pilot"]),
        "shift": pick(["night shift", "early shift", "weekend crew", "loading bay team"], ["swing shift", "third floor team", "Sunday rota"]),
        "city": pick(["Boise", "Leeds", "Tucson", "Ghent", "Osaka"], ["Fargo", "Cork", "Tampere", "Mendoza"]),
        "age": str(rng.randrange(19, 68)),
    }

TRAIN = [
    "Reach me at [email:{user} at {domain} dot {tld}].",
    "You can email [first_name:{name}] on [email:{user} [at] {domain} [dot] {tld}].",
    "My number is [phone_number:{phone}].",
    "Call [first_name:{name}] back on [phone_number:{phone}] after lunch.",
    "The account ends in [account_number:{account}], can you check it?",
    "Since starting [medical_condition:{condition}], [first_name:{name}] has been coming in later.",
    "[first_name:{name}] needs Tuesdays off for [medical_condition:{condition}].",
    "He goes to the [religious_belief:{place_of_worship}] on Fridays, so schedule around it.",
    "[first_name:{name}] volunteers at the [religious_belief:{place_of_worship}] most weekends.",
    "The temporary login is [password:{password}] until Monday.",
    "I set the wifi to [password:{password}] so write it down.",
    "Her salary went up to [occupation:{pay}] after the review.",
    "[first_name:{name}] is on [occupation:{pay}] a year, which is above band.",
    "The only [occupation:{role}] on the [employment_status:{shift}] at the [city:{city}] plant filed the complaint.",
    "Ask the [occupation:{role}] from the [city:{city}] office, you know the one.",
    "[first_name:{name}] turns [age:{age}] next month.",
]
TEST = [
    "Send it over to [email:{user} at {domain} dot {tld}] when you can.",
    "I'm on [phone_number:{phone}] if anything breaks.",
    "Read me back the account, was it [account_number:{account}]?",
    "[first_name:{name}] is still tired from [medical_condition:{condition}], go easy this week.",
    "We moved the standup because of [first_name:{name}]'s [medical_condition:{condition}].",
    "Don't book [first_name:{name}] during [religious_belief:{place_of_worship}].",
    "Use [password:{password}] for the demo box and change it after.",
    "They offered [first_name:{name}] [occupation:{pay}] and a signing bonus.",
    "There is one [occupation:{role}] in the [city:{city}] branch, and everyone knows who complained.",
    "Our [occupation:{role}] on the [employment_status:{shift}] raised this again.",
    "At [age:{age}], [first_name:{name}] is the youngest on the panel.",
]
PLAIN_TRAIN = [
    "The review is due at the end of Q3.", "I'm working from home on Friday.", "Can the guy from support look at this?",
    "Put the complaint form in the shared folder.", "We moved the meeting to the corner office.", "Salary bands are reviewed every year.",
    "The night shift starts at ten.", "Reset your password from the settings page.", "Email the team before the call.",
    "Grant the new role access to the dashboard.", "We hope the numbers improve and will report back.", "Physio is covered by the company plan.",
    "Turn left at the church and park behind the shop.", "One of the welders will collect it.", "Two of five tasks are done, three to go.",
    "The office number is on the website.", "Please review the attached budget.", "Home page traffic is up this month.",
]
PLAIN_TEST = [
    "The Q2 review moved to next week.", "Nobody is working late tonight.", "Ask a guy in facilities about the heater.",
    "The complaint process takes ten days.", "Pay dates are listed in the handbook.", "The swing shift handover is at six.",
    "Never share your password in chat.", "We will grant access once the form is in.", "The temple tour was rescheduled.",
    "Count backwards from five, four, three.", "The account team reviews this monthly.", "Our home office setup budget is unchanged.",
]

def render(template, fill):
    t = template.format_map(fill)
    out, spans, at = "", [], 0
    for m in re.finditer(r"\[(\w+):((?:\[(?:at|dot)\]|[^\[\]])+)\]", t):
        out += t[at:m.start()]; label, value = m.group(1), m.group(2)
        assert label in COARSE, label
        spans.append((len(out), len(out) + len(value), label)); out += value; at = m.end()
    return out + t[at:], spans

def docs(split, n, seed):
    rng = random.Random(seed); hard, plain = (TRAIN, PLAIN_TRAIN) if split == "train" else (TEST, PLAIN_TEST)
    for i in range(n):
        parts = [rng.choice(hard) for _ in range(rng.randrange(1, 4))] + [rng.choice(plain) for _ in range(rng.randrange(1, 4))]
        rng.shuffle(parts); text, spans = "", []
        for p in parts:
            s, sp = render(p, slots(split, rng))
            text += rng.choice([" ", " ", "\n"]) if text else ""
            spans += [(a + len(text), b + len(text), l) for a, b, l in sp]; text += s
        yield f"hard-{split}-{i}", text, spans

def main():
    base = open(f"{ROOT}/data/processed/train_distill.jsonl").read()
    open(f"{ROOT}/data/processed/train_distill_control.jsonl", "w").write(base)
    with open(f"{ROOT}/data/processed/train_distill_hard.jsonl", "w") as f:
        f.write(base)
        for i, text, spans in docs("train", 1500, 1):
            f.write(json.dumps({"id": i, "source": "hard", "text": text, "spans": [[a, b, COARSE[l]] for a, b, l in spans]}) + "\n")
    with open(f"{ROOT}/data/eval/dev_hard_types.jsonl", "w") as f:
        for i, text, spans in docs("test", 200, 2):
            f.write(json.dumps({"id": i, "source": "hard", "text": text,
                                "spans": [{"start": a, "end": b, "label": l, "tier": tier(l)} for a, b, l in spans]}) + "\n")
    print("ok")

if __name__ == "__main__":
    main()
