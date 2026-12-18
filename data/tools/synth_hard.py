"""Hardening helpers for the v2 "hard" synthetic packs (shared by the dev and held-out generators).

What makes these documents harder than v1, and how each is labelled (policy in research/data/DATASHEET.md):
  * one person under many surface forms: full name, "Okafor, Marguerite", "M. Okafor", first name, nickname
    (first_name), initials "MO" / "M.O." (name), email local-part, handle, a personal URL (url), a file name
  * obfuscated contacts: "marguerite dot okafor at acme dot com" (email), spaced / dotted / international phones
  * identifiers split across lines or table cells (one span that contains the line break)
  * typos in values (the gold value is the misspelled string as written) and length-preserving OCR noise applied
    after the document is built (offsets unchanged; gold covers the noisy characters)
  * non-US formats: IBAN, UK NI number and sort code, Indian PAN (tax_id) and Aadhaar (national_id), German tax ID,
    EU and Indian addresses, international phones, day-first dates
  * look-alike traps that are NOT gold: SSN/phone/card-shaped product and part codes, order numbers, public company
    and product names used as tools ("Microsoft Teams", "Workday", "Visa"), eponyms and public figures ("the Turing
    room", "a Benjamin Franklin quote"), generic roles ("the CFO", "Sam's manager" -> only "Sam" is gold)
"""
from __future__ import annotations
import random, re, string
from synth_common import Doc, slug, _half

EU_ADDR = [("Lindenstraße", "10115", "Berlin", "Germany"), ("Kastanienallee", "80331", "München", "Germany"), ("Rue des Tanneurs", "69002", "Lyon", "France"),
           ("Keizersgracht", "1015 CJ", "Amsterdam", "Netherlands"), ("Calle de Toledo", "28005", "Madrid", "Spain"), ("Via Garibaldi", "16124", "Genova", "Italy"),
           ("Avenue Louise", "1050", "Bruxelles", "Belgium"), ("Drottninggatan", "111 51", "Stockholm", "Sweden"), ("Rua Augusta", "1100-053", "Lisboa", "Portugal"),
           ("Herengracht", "1017 BZ", "Amsterdam", "Netherlands"), ("Mariahilfer Straße", "1070", "Wien", "Austria"), ("Grafton Street", "D02 VF65", "Dublin", "Ireland")]
IN_ADDR = [("MG Road", "Bengaluru", "560001", "Karnataka"), ("Linking Road, Bandra West", "Mumbai", "400050", "Maharashtra"), ("Park Street", "Kolkata", "700016", "West Bengal"),
           ("Anna Salai", "Chennai", "600002", "Tamil Nadu"), ("Banjara Hills Road No. 12", "Hyderabad", "500034", "Telangana"), ("FC Road, Shivajinagar", "Pune", "411005", "Maharashtra")]
TOOLS = ["Microsoft Teams", "Google Sheets", "Workday", "Salesforce", "Slack", "Zoom", "Jira", "Confluence", "SAP Concur", "Excel", "DocuSign", "Okta", "Apple Pay", "Visa", "Mastercard", "Amazon Web Services"]
EPONYMS = ["the Turing room", "the Ada Lovelace room", "a Gantt chart", "the Hopper conference room", "a Benjamin Franklin quote on the slide", "Pareto analysis",
           "the Nobel-style shortlist", "a Monte Carlo simulation", "Murphy's law", "the Peter principle", "a Kanban board", "the Fibonacci estimate"]
ROLES = ["the CFO", "our auditor", "the hiring manager", "the on-call engineer", "the payroll team", "legal", "the account manager", "the controller", "IT", "the DPO"]

class Ident:
    """One person and the surface forms we can write for them."""
    def __init__(self, p, rng, company_dom=None):
        self.p = p; f, l = p.first, p.last
        self.nick = nick(f, rng); self.ini = f[0] + l[0]
        self.dom = company_dom or "example.org"

    def mention(self, d: Doc, rng, forms=("full", "first", "nick", "init", "lastfirst", "initlast")):
        f = rng.choice(forms); p = self.p
        if f == "full": d.v(p.full, "name")
        elif f == "first": d.v(p.first, "first_name")
        elif f == "nick": d.v(self.nick, "first_name")
        elif f == "init": d.v(rng.choice([self.ini, f"{self.ini[0]}.{self.ini[1]}."]), "name")
        elif f == "lastfirst": d.v(f"{p.last}, {p.first}", "name")
        elif f == "initlast": d.v(f"{p.first[0]}. {p.last}", "name")
        elif f == "last": d.v(p.last, "last_name")
        elif f == "upper": d.v(p.full.upper(), "name")
        return d

def nick(first, rng):
    base = first.split("-")[0]
    n = base[:3] if len(base) > 4 and base[2] not in "aeiou" else base[:4]
    return n if len(n) >= 3 and n != base else base[:3] + rng.choice(["i", "y", "ie"])

def obfuscated_email(p, dom, rng):
    loc = rng.choice([f"{slug(p.first)}.{slug(p.last)}", f"{slug(p.first)}{slug(p.last)[0]}"]); host, tld = dom.rsplit(".", 1)
    return rng.choice([f"{loc} at {host} dot {tld}", f"{loc}[at]{host}[dot]{tld}", f"{loc} (at) {dom}", f"{loc.replace('.', ' dot ')} at {host} dot {tld}", f"{loc} AT {dom.upper()}"])

def typo(s, rng):
    if len(s) < 5: return s
    i = rng.randint(1, len(s) - 2); k = rng.choice(["drop", "swap", "double"])
    if k == "drop": return s[:i] + s[i + 1:]
    if k == "swap": return s[:i] + s[i + 1] + s[i] + s[i + 2:]
    return s[:i] + s[i] + s[i:]

OCR_MAP = {"l": "1", "1": "l", "O": "0", "0": "O", "S": "5", "5": "S", "e": "c", "B": "8", "I": "l", "m": "n", "g": "q", "a": "o"}

def ocr_noise(text: str, rng, rate=0.015):
    """Length-preserving character confusions, applied after Doc.build() so offsets stay valid."""
    out = list(text)
    for i, ch in enumerate(out):
        if ch in OCR_MAP and rng.random() < rate: out[i] = OCR_MAP[ch]
    return "".join(out)

def intl_phone(rng):
    return rng.choice([f"+44 20 {rng.randint(7000, 8999)} {rng.randint(1000, 9999)}", f"+49 30 {rng.randint(1000000, 99999999)}", f"+91 {rng.randint(70000, 99999)} {rng.randint(10000, 99999)}",
                       f"+33 1 {rng.randint(10, 99)} {rng.randint(10, 99)} {rng.randint(10, 99)} {rng.randint(10, 99)}", f"+353 1 {rng.randint(100, 999)} {rng.randint(1000, 9999)}",
                       f"+31 20 {rng.randint(100, 999)} {rng.randint(1000, 9999)}", f"+65 {rng.randint(6000, 9999)} {rng.randint(1000, 9999)}", f"0044 7{rng.randint(100, 999)} {rng.randint(100000, 999999)}"])

def spaced_phone(rng):
    d = f"{rng.randint(201, 989)}{rng.randint(201, 989)}{rng.randint(0, 9999):04d}"
    return rng.choice([" ".join(d), f"{d[:3]} {d[3:6]} {d[6:]}", f"{d[:3]}/{d[3:6]}-{d[6:]}", f"({d[:3]}){d[3:6]}{d[6:]}", f"{d[:3]}-{d[3:6]}-{d[6:]} x{rng.randint(10, 999)}"])

def pan(rng):
    U = string.ascii_uppercase
    return "".join(rng.choice(U) for _ in range(3)) + "P" + rng.choice(U) + f"{rng.randint(1000, 9999)}" + rng.choice(U)
def aadhaar(rng): return f"{rng.randint(2, 9)}{rng.randint(100, 999)} {rng.randint(1000, 9999)} {rng.randint(1000, 9999)}"
def nino(rng):
    return f"{rng.choice('ABCEGHJKLMNOPRSTWXYZ')}{rng.choice('ABCEGHJKLMNPRSTWXYZ')} {rng.randint(10, 99)} {rng.randint(10, 99)} {rng.randint(10, 99)} {rng.choice('ABCD')}"
def de_taxid(rng): return f"{rng.randint(1, 9)}{rng.randint(0, 9)} {rng.randint(100, 999)} {rng.randint(100, 999)} {rng.randint(100, 999)}"
def sort_code(rng): return f"{rng.randint(10, 99)}-{rng.randint(10, 99)}-{rng.randint(10, 99)}"

# ---- traps (never gold)
def trap_code(rng):
    return rng.choice([f"PN {rng.randint(100, 899)}-{rng.randint(10, 99)}-{rng.randint(1000, 9999)}", f"SKU {rng.randint(1000, 9999)}-{rng.randint(1000, 9999)}-{rng.randint(1000, 9999)}-{rng.randint(1000, 9999)}",
                       f"build {rng.randint(200, 999)}.{rng.randint(100, 999)}.{rng.randint(1000, 9999)}", f"order #{rng.randint(10**11, 10**12)}", f"PO {rng.randint(4500000000, 4599999999)}",
                       f"ISIN US{rng.randint(10**9, 10**10 - 1)}", f"GL {rng.randint(100000, 999999)}-{rng.randint(10, 99)}", f"REQ{rng.randint(100000, 999999)}",
                       f"case {rng.randint(10**7, 10**8)}", f"v{rng.randint(1, 9)}.{rng.randint(0, 20)}.{rng.randint(0, 99)}", f"Form {rng.randint(1000, 9999)}-{rng.choice('ABCX')}",
                       f"room {rng.randint(1, 9)}.{rng.randint(10, 99)}", f"ext. {rng.randint(1000, 9999)}", f"HS code {rng.randint(1000, 9999)}.{rng.randint(10, 99)}.{rng.randint(10, 99)}"])
def trap_tool(rng): return rng.choice(TOOLS)
def trap_eponym(rng): return rng.choice(EPONYMS)
def trap_role(rng): return rng.choice(ROLES)

def eu_addr(rng, split):
    st, pc, city, ctry = rng.choice(_half(EU_ADDR, split))
    num = str(rng.randint(1, 180)); street = f"{st} {num}" if ctry in ("Germany", "Netherlands", "Austria", "Sweden", "Italy", "Spain", "Belgium", "Portugal") else f"{num} {st}"
    return street, pc, city, ctry

def in_addr(rng, split):
    st, city, pc, state = rng.choice(_half(IN_ADDR, split))
    return f"Flat {rng.randint(1, 20)}{rng.choice('ABCD')}, {rng.choice(['Shanti', 'Prestige', 'Sai Krupa', 'Green Glen', 'Lake View'])} Apartments, {st}", city, pc, state

def put_split(d: Doc, value: str, label: str, rng, width=None):
    """Write an identifier broken across a line (PDF-to-text wrap); one gold span that includes the break."""
    if len(value) < 8: return d.v(value, label)
    cut = width or rng.randint(4, len(value) - 3)
    while cut < len(value) - 1 and value[cut - 1] == " ": cut += 1
    v = value[:cut].rstrip() + "\n" + value[cut:].lstrip()
    return d.v(v, label)
