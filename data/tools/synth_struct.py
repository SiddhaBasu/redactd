"""Helpers for the structured-payments packs (H4): ISO 20022, SWIFT MT, FIX, NACHA, EDIFACT, W-2/1099, CSV/JSON.

Every gold span carries an extra key "role":
  * "party"       - a value that sits in a customer / counterparty slot: debtor, creditor, ultimate parties, account
                    owner, beneficiary, ordering customer, employee, 1099 recipient, FIX client / trader / customer
                    account, EDIFACT NAD/CTA/COM/FII of a trading party, and the transaction's own dates.
  * "institution" - a value that sits in a bank / agent / institution slot: agent and servicer BICs, names and branch
                    addresses, clearing / routing / sort codes, nostro accounts (MT 53B), FIX executing / clearing firm
                    BICs, NACHA ODFI / RDFI routing and the originator's company id, the employer on a W-2 (name,
                    address, EIN, state id) and the payer on a 1099 (name, address, phone, TIN, RTN).
Role follows the field's position (the "nearest role ancestor" rule in research/briefs/B10-field-dictionary.md), not
whether the holder is a person or a company. Labels themselves follow the current taxonomy unchanged: institution
identifiers stay gold DIRECT (swift_bic, bank_routing_number, tax_id, account_number), so the pack can be scored with
all gold (today's policy) or with party gold only (if the owner rules institution identifiers non-personal).

Never gold (by design, as in the field dictionary's never_redact list): amounts, currencies, counts, control sums,
message / payment / trace / UETR references, LEIs, GLNs, ISINs, CUSIPs, code-list values, country codes.
"""
from __future__ import annotations
import contextlib, random, string
from synth_common import Doc, Address, _half, aba, bic, slug
from synth_hard import EU_ADDR

class RDoc(Doc):
    """Doc whose spans carry role="party"|"institution"; the default role is switched with `with d.inst():`."""
    def __init__(self):
        super().__init__(); self.role = "party"

    def v(self, value, label, role=None):
        super().v(value, label)
        if label: self.spans[-1]["role"] = role or self.role
        return self

    def I(self, value, label): return self.v(value, label, "institution")
    def Pt(self, value, label): return self.v(value, label, "party")

    @contextlib.contextmanager
    def inst(self):
        old = self.role; self.role = "institution"
        try: yield self
        finally: self.role = old

    def build(self):
        text, spans = super().build()
        assert all(s.get("role") in ("party", "institution") for s in spans), "span without role"
        return text, spans

# Fictional banks (name, country). Split by index parity like the other pools: dev = even, held-out = odd.
_BANKS = [("Larkmoor Commercial Bank", "US"), ("Saltcombe Savings Bank", "GB"), ("Brackenridge National Bank", "US"), ("Harrowgate Trust Bank", "GB"),
          ("Kestrelmark Bank AG", "DE"), ("Banque Valmorel", "FR"), ("Noorderzee Bank N.V.", "NL"), ("Wexcombe Federal Credit Union", "US"),
          ("Ostwald Handelsbank", "DE"), ("Crédit Lunaret", "FR"), ("Pinemarsh Community Bank", "US"), ("Amstelvoort Bank", "NL"),
          ("Calderbrook Bank plc", "GB"), ("Banco Serravento", "ES"), ("Tannery Row Savings", "US"), ("Liffeyside Bank DAC", "IE"),
          ("Rheinhalde Sparkasse", "DE"), ("Ironbridge Merchant Bank", "GB"), ("Caja Almendral", "ES"), ("Glenmorrow Bank of Commerce", "US"),
          ("Banque du Quai Vert", "FR"), ("Shannonbridge Bank", "IE"), ("Westerdok Bank", "NL"), ("Coldwater Valley Bank", "US")]
CC_CCY = {"US": "USD", "GB": "GBP", "DE": "EUR", "FR": "EUR", "NL": "EUR", "ES": "EUR", "IE": "EUR"}

class Bank:
    """One institution: name, BIC, a domestic clearing code, and a branch address (all fictional)."""
    def __init__(self, rng: random.Random, P, split: str, cc: str | None = None):
        pool = [b for b in _half(_BANKS, split) if cc is None or b[1] == cc] or _half(_BANKS, split)
        self.name, self.cc = rng.choice(pool)
        letters = "".join(c for c in slug(self.name).upper() if c.isalpha())
        b4 = (letters[:2] + "".join(rng.choice(string.ascii_uppercase) for _ in range(2)))
        self.bic8 = b4 + self.cc + rng.choice(["2L", "33", "22", "3N", "44", "HH"])
        self.bic = self.bic8 + rng.choice(["", "XXX", f"{rng.choice('ABCDEFGHJK')}{rng.randint(10, 99)}"])
        self.aba = aba(rng); self.sort = f"{rng.randint(10, 99)}{rng.randint(10, 99)}{rng.randint(10, 99)}"
        self.addr = BranchAddr(rng, P, split, self.cc)

class BranchAddr:
    """Address split into ISO 20022 parts: street name, building number, postcode, town, (state), country code."""
    def __init__(self, rng, P, split, cc):
        self.cc = cc; self.state = None
        if cc == "US":
            a = Address(rng, P); num, name = a.street.split(" ", 1)
            self.bldg = num; self.street = name.split(",")[0]; self.town, self.state, self.pc = a.city, a.state, a.zip
        elif cc in ("GB", "IE"):
            self.bldg = str(rng.randint(1, 240)); self.street = rng.choice(P.street)
            self.town, self.pc = rng.choice(P.uk_city) if cc == "GB" else rng.choice([("Kilkenny", "R95 TX24"), ("Cork", "T12 RW26"), ("Galway", "H91 E2K3"), ("Limerick", "V94 T9PX")][(0 if split == "dev" else 1)::2])
        else:
            opts = [x for x in _half(EU_ADDR, split) if {"DE": "Germany", "FR": "France", "NL": "Netherlands", "ES": "Spain"}.get(cc) == x[3]] or _half(EU_ADDR, split)
            st, pc, town, _ = rng.choice(opts); self.street, self.pc, self.town = st, pc, town; self.bldg = str(rng.randint(1, 180))
    def line(self):
        """One-line street address as written in free-text fields."""
        return f"{self.bldg} {self.street}" if self.cc in ("US", "GB", "IE", "FR") else f"{self.street} {self.bldg}"

def party_addr(rng, P, split, cc=None):
    cc = cc or rng.choice(["US", "US", "GB", "DE", "FR", "NL", "ES", "IE"])
    return BranchAddr(rng, P, split, cc)

# ---------------------------------------------------------------- never-gold references (traps by design)
def lei(rng): return "".join(rng.choice(string.ascii_uppercase + string.digits) for _ in range(18)) + f"{rng.randint(10, 99)}"
def gln(rng): return str(rng.randint(10**12, 10**13 - 1))
def uetr(rng): return f"{rng.getrandbits(32):08x}-{rng.getrandbits(16):04x}-4{rng.getrandbits(12):03x}-{rng.choice('89ab')}{rng.getrandbits(12):03x}-{rng.getrandbits(48):012x}"
def ref(rng, pfx="", n=10): return pfx + "".join(rng.choice(string.ascii_uppercase + string.digits) for _ in range(n))
def isin(rng): return rng.choice(["US", "GB", "DE", "IE"]) + "".join(rng.choice(string.digits + string.ascii_uppercase) for _ in range(9)) + str(rng.randint(0, 9))

def xml_esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
