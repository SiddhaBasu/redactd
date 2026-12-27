"""Optional name-shape extension of the never-un-redact guard (EXP-001 v2b). The hard dev sets show the model filing
person names under DEMOGRAPHIC / ORG / ADDRESS / SECRET: initials ("A.B.", "SM"), ALL-CAPS names in bank lines,
"Surname, Given", short nicknames, login handles. A finding of those types whose value has a person-name SHAPE is
never dropped. Shapes only (no name lists), so it does not memorise generator vocabularies."""
import re
ORGW = re.compile(r"\b(inc|llc|ltd|plc|corp|corporation|company|co|bank|banking|fund|funds|group|partners|capital|trust|holdings|"
                  r"department|dept|committee|board|services|solutions|systems|technologies|association|authority|agency|university|"
                  r"college|institute|insurance|financial|securities|investments|management|advisors|associates|foundation|council|"
                  r"office|ministry|federal|national|international|global|team|division|unit|plan|policy|account|act|agreement|"
                  r"program|report|street|st|avenue|ave|road|rd|drive|lane|city|county|state)\b", re.I)
TOK = r"(?:[A-Z][a-z]+(?:['-][A-Z]?[a-z]+)?|[A-Z]{2,}(?:['-][A-Z]+)?|[A-Z]\.)"
SHAPES = [re.compile(TOK + r"(?:\s+" + TOK + r"){0,2}"),          # Title Case / ALL CAPS, 1-3 tokens
          re.compile(r"(?:[A-Z]\.?){2,3}"),                          # initials
          re.compile(TOK + r",\s*" + TOK + r"(?:\s+" + TOK + r")?"),  # Surname, Given
          re.compile(r"[a-z][a-z0-9]*[._]?[a-z0-9]+")]                 # login handle / lowercase single token
def nameish(v: str) -> bool:
    v = v.strip()
    return 2 <= len(v) <= 40 and not ORGW.search(v) and any(s.fullmatch(v) for s in SHAPES)
