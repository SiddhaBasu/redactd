"""Shared pieces for the synthetic work / finance evaluation packs (no LLM, no real people, no scraped data).

Every document is assembled with `Doc`, which appends text piece by piece and records a gold span at the moment a
value is written, so offsets are correct by construction; `Doc.build()` re-checks text[start:end] == value for every
span before a row is returned. `validate_eval.py` checks the written files again from the outside.

Value pools are split into two disjoint halves ("dev" and "heldout") so a held-out generator never reuses a dev
first name, surname, company, street or city. Checksummed identifiers (Luhn, ABA, IBAN mod-97) are generated valid.
All values are fictional; any match with a real person, account or company is coincidental.
"""
from __future__ import annotations
import os, random, re, string, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "bench")); sys.path.insert(0, ROOT)
from taxonomy import tier as _tier
from redactd.coarse import COARSE

# ---------------------------------------------------------------- document builder
class Doc:
    """Append-only builder. f("Dear {fn},", fn=(value, label)) writes value and records a span; plain str = no span."""
    def __init__(self):
        self.parts: list[str] = []; self.spans: list[dict] = []; self.n = 0; self._vals: list[str] = []

    def t(self, s: str):
        self.parts.append(s); self.n += len(s); return self

    def v(self, value: str, label: str | None):
        value = str(value)
        if label:
            if label not in COARSE: raise ValueError(f"label not in COARSE: {label}")
            if value != value.strip() or not value: raise ValueError("gold value has outer whitespace or is empty")
            self.spans.append({"start": self.n, "end": self.n + len(value), "label": label, "tier": _tier(label)})
            self._vals.append(value)
        return self.t(value)

    def f(self, tpl: str, **kw):
        """Template with {key} placeholders; kw values are str (no span) or (value, label) / (value, None)."""
        pos = 0
        for m in re.finditer(r"\{(\w+)\}", tpl):
            self.t(tpl[pos:m.start()]); x = kw[m.group(1)]
            if isinstance(x, tuple): self.v(*x)
            else: self.t(str(x))
            pos = m.end()
        return self.t(tpl[pos:])

    def embed(self, sub: "Doc", prefix: str = ""):
        """Copy another Doc in, putting `prefix` before every line (quoted replies); spans are shifted."""
        text, spans = sub.build(); lines = text.split("\n"); off_new = []; pos = 0; out = []
        base = self.n
        for i, line in enumerate(lines):
            off_new.append((pos, base + sum(len(x) for x in out) + len(prefix)))
            out.append(prefix + line + ("\n" if i < len(lines) - 1 else "")); pos += len(line) + 1
        for s in spans:
            li = max(i for i, (p, _) in enumerate(off_new) if p <= s["start"]); p, q = off_new[li]
            ns = dict(s, start=q + s["start"] - p, end=q + s["end"] - p)
            self.spans.append(ns); self._vals.append(text[s["start"]:s["end"]])
        return self.t("".join(out))

    def build(self):
        text = "".join(self.parts)
        for s, val in zip(self.spans, self._vals):
            assert text[s["start"]:s["end"]] == val, "offset mismatch"
        spans = sorted(self.spans, key=lambda s: (s["start"], s["end"]))
        for a, b in zip(spans, spans[1:]):
            assert a["end"] <= b["start"], "overlapping gold spans"
        return text, spans

# ---------------------------------------------------------------- value pools (split by index parity: dev = even, heldout = odd)
_FIRST = """Adaeze Aiko Alejandro Alessia Amaru Anahita Anouk Ansel Aroha Astrid Ayodele Bao Beatriz Bilal Birgit Bongani Caius
Camille Cassius Celeste Chiara Cormac Dagny Dalia Darius Delphine Desmond Dilnoza Dorothea Eamon Ebru Edmund Elif Elodie Emre
Esperanza Eun-ji Ezinne Fadil Fenna Fintan Folasade Gaspard Gwendolyn Habib Halima Hamish Hanne Harriet Henrik Hiroshi Idris
Ilse Imani Iolanthe Isidro Jacinta Jarrah Jessamy Joaquin Jolien Juniper Kalinda Kamau Karolina Keanu Kenji Kiran Klaus
Laleh Lars Leocadia Lior Lucinda Lukas Mabel Magnus Mahala Malik Marguerite Matthias Maximilian Meera Mehmet Milos Mirela
Moana Nikhil Nilufar Noor Oisin Olumide Ondine Orla Osvaldo Paloma Pavel Perpetua Philippa Quinlan Radhika Rafferty Rania
Reuben Rhiannon Rohan Rosalia Ruairi Sabine Saoirse Sebastiao Selin Seraphina Shirin Sigrid Solveig Soren Sunniva Tadhg
Talia Tariq Teodora Thandiwe Theo Tiago Tomasz Ugo Valentina Vasilis Vesna Wilhelmina Xiomara Yannick Yaw Yevgenia Yusuf
Zainab Zbigniew Zelda Zuri Anneliese Benedikt Cosima Dunstan Evander Florentyna Gideon Hester Ignatius Jovana Kasimir
Linnea Mireille Norberto Octavia Peregrine Quillon Rosamund Severin Tullia Ulrika Wendeline Ximena Yolanda Zoltan""".split()
_LAST = """Abara Achebe Alcantara Amundsen Andrada Arkwright Ashdown Babatunde Ballantyne Barzani Beaumont Bettencourt Blackwood
Bramwell Brennan Cabrera Calloway Carmody Castellano Chakraborty Chiwetel Coutinho Crowther Dahlberg Dambrauskas Delahunt
Desrosiers Dimitriou Donnelly Drummond Ekwueme Ellingsen Esterhazy Fairbanks Falconer Fennimore Fitzgerald Fonseca Galbraith
Garnier Ghosh Gilchrist Goldberg Gorecki Greenhalgh Gunawardena Haddad Halloran Hartigan Haverford Hegarty Holmgren Huxtable
Ibrahimovic Iyer Jankowski Jauregui Kalnins Karimi Kavanagh Kettering Kimathi Kirkpatrick Koenig Krishnamurthy Lachance
Lamont Lazaridis Leventhal Llewellyn Lowenstein Macalister Madsen Malhotra Marchetti Mbatha McAllister Mendelsohn Merriweather
Mistry Molyneux Montague Moreau Mukherjee Nakashima Navarro Nkemelu Northcott Nyberg Obradovic Ogunleye Okafor Oyelaran
Pacheco Pemberton Pereira Pettersen Quaresma Radcliffe Rajapaksa Ravensworth Rietveld Rosenquist Sabharwal Salonen Santangelo
Schreiber Sekibo Shaughnessy Silvestri Sinclair Southgate Stavros Strathmore Sundqvist Tavernier Thackeray Thistlewood
Toivonen Trevelyan Uchenna Underhill Vandermeer Varga Velasquez Wainwright Wakefield Whitlock Wojcik Yamamoto Yeboah Zaragoza
Zielinski Zimmerman Alvarado Bellweather Corrigan Dunleavy Etheridge Frobisher Gallimore Hollingsworth Ingleby Jessop""".split()
_COMPANY = """Brightwater Analytics|Halvorsen Freight|Corvid Systems|Larkspur Biotech|Meridian Loom|Tallgrass Robotics|Quillfeather Media
|Saltmarsh Logistics|Ferncliff Software|Oakhollow Foods|Bluestem Energy|Kittiwake Labs|Ridgeback Security|Juniper Row Health|Copperline Telecom
|Stonebridge Outfitters|Westerly Data Co.|Harbinger Aerospace|Lantern Hill Studios|Pikestaff Manufacturing|Silverbirch Consulting|Thornbury Retail Group
|Glasswing Networks|Aldermoor Pharmaceuticals|Wrenfield Partners|Cobaltine Inc.|Marigold Hospitality|Northgale Shipping|Peregrine Fintech|Sablewood Furniture
|Tidewater Instruments|Elmstead Engineering|Fernhill Insurance Brokers|Greyfriars Capital|Hollowpine Games|Ivorygate Textiles|Kelpie Marine|Lindenhall Clinics
|Mossbank Construction|Nettlecombe Dairy|Orchardine Beverages|Pennywhistle Toys|Redfern Semiconductors|Starling Payments|Umberleigh Mining|Vantablue Optics""".replace("\n", "").split("|")
_STREET = """Alder Brook Road|Bellflower Lane|Cassidy Street|Dunmore Avenue|Elmhurst Court|Foxglove Way|Garrison Road|Hawthorn Terrace|Ironwood Drive
|Juniper Hollow|Kingfisher Close|Lockhart Street|Mulberry Lane|Netherby Road|Orchard Vale|Pinecrest Boulevard|Quayside Walk|Rowan Grove
|Sandpiper Drive|Tamarack Avenue|Upland Road|Valewood Crescent|Willowmere Street|Yarrow Place|Ashcombe Avenue|Birchfield Road|Coldharbour Lane
|Driftwood Drive|Eastbrook Parkway|Fairmount Avenue|Glenhaven Road|Heathercliff Lane|Inglewood Street|Jessamine Court|Knollwood Drive|Larchmont Road""".replace("\n", "").split("|")
_CITY = [("Ashford", "CT", "06278"), ("Bellingham", "WA", "98225"), ("Carbondale", "IL", "62901"), ("Durango", "CO", "81301"),
         ("Eugene", "OR", "97401"), ("Frederick", "MD", "21701"), ("Gainesville", "FL", "32601"), ("Harrisonburg", "VA", "22801"),
         ("Ithaca", "NY", "14850"), ("Joplin", "MO", "64801"), ("Kalamazoo", "MI", "49007"), ("Lafayette", "LA", "70501"),
         ("Missoula", "MT", "59801"), ("Norman", "OK", "73069"), ("Ogden", "UT", "84401"), ("Pueblo", "CO", "81003"),
         ("Quincy", "MA", "02169"), ("Roanoke", "VA", "24011"), ("Santa Fe", "NM", "87501"), ("Tallahassee", "FL", "32301"),
         ("Utica", "NY", "13501"), ("Valdosta", "GA", "31601"), ("Wichita", "KS", "67202"), ("Yakima", "WA", "98901"),
         ("Asheville", "NC", "28801"), ("Bozeman", "MT", "59715"), ("Chattanooga", "TN", "37402"), ("Duluth", "MN", "55802"),
         ("Erie", "PA", "16501"), ("Flagstaff", "AZ", "86001"), ("Greenville", "SC", "29601"), ("Hilo", "HI", "96720")]
_UK_CITY = [("Harrogate", "HG1 2RQ"), ("Ipswich", "IP4 1AB"), ("Lancaster", "LA1 4XQ"), ("Norwich", "NR2 3DD"), ("Shrewsbury", "SY1 1PL"),
            ("Truro", "TR1 2SJ"), ("Worcester", "WR1 3JX"), ("Carlisle", "CA3 8LE"), ("Stirling", "FK8 2BP"), ("Exeter", "EX4 3RT")]
PERSONAL_DOMAINS = ["gmail.com", "outlook.com", "yahoo.com", "proton.me", "icloud.com", "fastmail.com", "hotmail.co.uk", "aol.com"]

def _half(xs, split):
    return [x for i, x in enumerate(xs) if (i % 2 == 0) == (split == "dev")]

class Pools:
    def __init__(self, split: str):
        assert split in ("dev", "heldout")
        self.first = _half(_FIRST, split); self.last = _half(_LAST, split); self.company = _half(_COMPANY, split)
        self.street = _half(_STREET, split); self.city = _half(_CITY, split); self.uk_city = _half(_UK_CITY, split)

# ---------------------------------------------------------------- people, contact, address
def slug(s): return re.sub(r"[^a-z0-9]", "", s.lower())

class Person:
    def __init__(self, rng: random.Random, P: Pools, company_domain: str | None = None):
        self.first = rng.choice(P.first); self.last = rng.choice(P.last)
        self.full = f"{self.first} {self.last}"
        f, l = slug(self.first), slug(self.last)
        self.handle = rng.choice([f"{f}.{l}", f"{f[0]}{l}", f"{f}{l[0]}", f"{f}_{l}", f"{f}.{l[0]}"])
        self.work_email = f"{rng.choice([f'{f}.{l}', f'{f[0]}{l}', f'{f}{l[:1]}', f'{f}_{l}'])}@{company_domain}" if company_domain else None
        self.personal_email = f"{rng.choice([f'{f}{l}', f'{f}.{l}', f'{l}.{f}', f'{f}{rng.randint(10, 99)}'])}{rng.choice(['', str(rng.randint(1, 999))])}@{rng.choice(PERSONAL_DOMAINS)}"
        self.phone = us_phone(rng); self.mobile = us_phone(rng)
        self.emp_id = rng.choice(["E", "EMP-", "", "W"]) + str(rng.randint(10000, 999999))
        self.dob = rand_date(rng, 1958, 2003)
        self.ssn = ssn(rng)

def company_domain(name: str, rng: random.Random):
    base = slug(name.replace("Inc.", "").replace("Co.", "").replace("Group", ""))
    return base[:14] + rng.choice([".com", ".io", ".co", ".net"])

def us_phone(rng):
    a, b, c = rng.randint(201, 989), rng.randint(201, 989), rng.randint(0, 9999)
    return rng.choice([f"({a}) {b}-{c:04d}", f"{a}-{b}-{c:04d}", f"+1 {a} {b} {c:04d}", f"{a}.{b}.{c:04d}", f"+1-{a}-{b}-{c:04d}"])

def uk_phone(rng):
    return rng.choice([f"+44 20 {rng.randint(7000, 8999)} {rng.randint(1000, 9999)}", f"07{rng.randint(100, 999)} {rng.randint(100000, 999999)}",
                       f"+44 7{rng.randint(100, 999)} {rng.randint(100, 999)} {rng.randint(100, 999)}"])

class Address:
    def __init__(self, rng, P: Pools):
        self.street = f"{rng.randint(2, 9899)} {rng.choice(P.street)}"
        if rng.random() < 0.25: self.street += rng.choice([f", Apt {rng.randint(1, 40)}{rng.choice('ABCD')}", f", Suite {rng.randint(100, 950)}", f", Unit {rng.randint(1, 30)}"])
        self.city, self.state, self.zip = rng.choice(P.city)
        if rng.random() < 0.3: self.zip = f"{self.zip}-{rng.randint(1000, 9999)}"

def put_address(d: Doc, a: Address, sep=", ", style="inline"):
    """Writes street, city, state, zip with spans (street_address direct; city/state/postcode indirect)."""
    d.v(a.street, "street_address")
    d.t(sep if style == "inline" else "\n")
    d.v(a.city, "city"); d.t(", "); d.v(a.state, "state"); d.t(" "); d.v(a.zip, "postcode")
    return d

# ---------------------------------------------------------------- dates and times
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
DOW = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

def rand_date(rng, y0, y1):
    import datetime as dt
    start = dt.date(y0, 1, 1).toordinal(); end = dt.date(y1, 12, 28).toordinal()
    return dt.date.fromordinal(rng.randint(start, end))

def fmt_date(d, style):
    return {"iso": d.isoformat(), "us": f"{d.month:02d}/{d.day:02d}/{d.year}", "eu": f"{d.day:02d}/{d.month:02d}/{d.year}",
            "long": f"{MONTHS[d.month - 1]} {d.day}, {d.year}", "dmy": f"{d.day} {MONTHS[d.month - 1]} {d.year}",
            "short": f"{MONTHS[d.month - 1][:3]} {d.day}, {d.year}", "dot": f"{d.day:02d}.{d.month:02d}.{d.year}"}[style]

def any_date(rng, d):
    return fmt_date(d, rng.choice(["iso", "us", "long", "dmy", "short"]))

def rand_time(rng, ampm=None):
    h, m = rng.randint(7, 19), rng.choice([0, 5, 10, 15, 20, 30, 35, 40, 45, 50, 55, rng.randint(0, 59)])
    if ampm is None: ampm = rng.random() < 0.6
    return f"{(h - 1) % 12 + 1}:{m:02d} {'AM' if h < 12 else 'PM'}" if ampm else f"{h:02d}:{m:02d}"

# ---------------------------------------------------------------- identifiers
def ssn(rng):
    a = rng.randint(1, 665); a = 667 if a == 666 else a
    return f"{a:03d}-{rng.randint(1, 99):02d}-{rng.randint(1, 9999):04d}"

def ein(rng): return f"{rng.randint(10, 88):02d}-{rng.randint(1000000, 9999999)}"

def luhn_complete(prefix, length, rng):
    digits = [int(c) for c in prefix] + [rng.randint(0, 9) for _ in range(length - len(prefix) - 1)]
    s = 0
    for i, dgt in enumerate(reversed(digits)):
        x = dgt * 2 if i % 2 == 0 else dgt
        s += x - 9 if x > 9 else x
    return "".join(map(str, digits)) + str((10 - s % 10) % 10)

def card(rng, grouped=True):
    kind = rng.choice(["visa", "visa", "mc", "amex", "disc"])
    if kind == "amex":
        n = luhn_complete(rng.choice(["34", "37"]), 15, rng); return f"{n[:4]} {n[4:10]} {n[10:]}" if grouped else n
    n = luhn_complete({"visa": "4", "mc": str(rng.randint(51, 55)), "disc": "6011"}[kind], 16, rng)
    sep = rng.choice([" ", "-"]) if grouped else ""
    return sep.join(n[i:i + 4] for i in range(0, 16, 4))

def aba(rng):
    d = [int(c) for c in f"{rng.choice(list(range(1, 13)) + list(range(21, 33))):02d}"] + [rng.randint(0, 9) for _ in range(6)]
    c = (10 - (3 * (d[0] + d[3] + d[6]) + 7 * (d[1] + d[4] + d[7]) + (d[2] + d[5])) % 10) % 10
    return "".join(map(str, d)) + str(c)

def _iban_check(cc, bban):
    num = "".join(str(int(ch, 36)) for ch in (bban + cc + "00"))
    return f"{98 - int(num) % 97:02d}"

def iban(rng, cc=None, grouped=None):
    cc = cc or rng.choice(["GB", "DE", "FR", "NL", "ES", "IE"])
    up = string.ascii_uppercase
    bban = {"GB": lambda: "".join(rng.choice(up) for _ in range(4)) + "".join(str(rng.randint(0, 9)) for _ in range(14)),
            "IE": lambda: "".join(rng.choice(up) for _ in range(4)) + "".join(str(rng.randint(0, 9)) for _ in range(14)),
            "DE": lambda: "".join(str(rng.randint(0, 9)) for _ in range(18)),
            "FR": lambda: "".join(str(rng.randint(0, 9)) for _ in range(23)),
            "NL": lambda: "".join(rng.choice(up) for _ in range(4)) + "".join(str(rng.randint(0, 9)) for _ in range(10)),
            "ES": lambda: "".join(str(rng.randint(0, 9)) for _ in range(20))}[cc]()
    s = cc + _iban_check(cc, bban) + bban
    if grouped is None: grouped = rng.random() < 0.5
    return " ".join(s[i:i + 4] for i in range(0, len(s), 4)) if grouped else s

def bic(rng, cc=None):
    cc = cc or rng.choice(["US", "GB", "DE", "FR", "NL", "SG", "CH"])
    b = "".join(rng.choice(string.ascii_uppercase) for _ in range(4)) + cc + rng.choice(["33", "2L", "22", "3N", "44", "XX"])
    return b + (rng.choice(["XXX", "", "", "A01", "100"]))

def acct(rng, lo=8, hi=12): return "".join(str(rng.randint(0, 9)) for _ in range(rng.randint(lo, hi)))
def passport(rng): return rng.choice([str(rng.randint(100000000, 999999999)), rng.choice("CEGHKLMNPX") + str(rng.randint(10000000, 99999999))])
def dl_number(rng):
    return rng.choice([f"{rng.choice(string.ascii_uppercase)}{rng.randint(100, 999)}-{rng.randint(1000, 9999)}-{rng.randint(1000, 9999)}",
                       f"{rng.choice(string.ascii_uppercase)}{rng.randint(1000000, 9999999)}", f"{rng.randint(100000000, 999999999)}"])
def ipv4(rng): return rng.choice([f"10.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}", f"192.168.{rng.randint(0, 255)}.{rng.randint(1, 254)}",
                                  f"{rng.randint(23, 223)}.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}"])
def ipv6(rng): return ":".join(f"{rng.randint(0, 65535):x}" for _ in range(8))
def mac(rng): return rng.choice([":", "-"]).join(f"{rng.randint(0, 255):02X}" for _ in range(6))
def serial(rng): return "".join(rng.choice(string.ascii_uppercase + string.digits) for _ in range(rng.choice([10, 12])))
def vin(rng): return "".join(rng.choice("ABCDEFGHJKLMNPRSTUVWXYZ0123456789") for _ in range(17))
def plate(rng): return rng.choice([f"{rng.choice(string.ascii_uppercase)}{rng.choice(string.ascii_uppercase)}{rng.choice(string.ascii_uppercase)}-{rng.randint(1000, 9999)}",
                                   f"{rng.randint(1, 9)}{rng.choice(string.ascii_uppercase)}{rng.choice(string.ascii_uppercase)}{rng.choice(string.ascii_uppercase)}{rng.randint(100, 999)}"])
def password(rng):
    w = rng.choice(["Maple", "Copper", "Falcon", "Rocket", "Tundra", "Pepper", "Cobalt", "Harbor"])
    return rng.choice([f"{w}{rng.randint(10, 99)}!{rng.choice('xqzk')}{rng.randint(0, 9)}", f"Tmp-{rng.randint(1000, 9999)}-{w.lower()}#",
                       "".join(rng.choice(string.ascii_letters + string.digits + "!@#$%") for _ in range(12))])
def money(rng, lo, hi, cents=True):
    x = rng.uniform(lo, hi)
    return f"{x:,.2f}" if cents else f"{int(round(x, -2)):,}"

# ---------------------------------------------------------------- look-alike non-PII (never gold)
PRODUCTS = ["Atlas", "Nimbus", "Halcyon", "Keystone", "Polaris", "Sundial", "Beacon", "Tessera", "Lodestar", "Mosaic", "Cinder", "Quarry"]
TEAMS = ["Platform Infra", "Growth Marketing", "Payments Core", "Data Engineering", "People Ops", "Customer Success", "FP&A", "Security Ops",
         "Mobile", "Revenue Ops", "Procurement", "Legal & Compliance", "Facilities", "Brand Studio", "Talent Acquisition", "Treasury"]
ROOMS = ["Juniper", "Room 4B", "Boardroom 2", "Huddle 3.12", "Cedar", "Fishbowl", "Lighthouse", "Zoom bridge 3"]
TITLES = ["Senior Software Engineer", "Product Manager", "Staff Data Scientist", "Engineering Manager", "HR Business Partner",
          "Account Executive", "Financial Analyst", "Director of Operations", "UX Researcher", "Recruiter", "Payroll Specialist",
          "IT Support Technician", "Head of Finance", "Customer Success Manager", "Marketing Coordinator", "VP of Sales",
          "Office Manager", "Security Engineer", "Controller", "Talent Partner"]
