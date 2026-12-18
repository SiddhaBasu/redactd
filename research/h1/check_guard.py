"""Regression checks for the never-un-redact guard (data.guarded). DEV sets only. Prints counts, never text. Exit 1 on failure.
  1. No card-expiry-shaped DATE finding (MM/YY, MM/YYYY) is droppable.
  2. No bare-number DATE fragment (e.g. "155" of "155,000") is droppable.
  3. No markup tag name (<Tag>, </Tag>) is droppable (those go to H4).
  4. No ADDRESS or SECRET finding is droppable.
  5. Every FP-AUDIT-2 item labelled (b) real PII is guarded (sample regenerated with the audit's own seed and order).
    python research/h1/check_guard.py
"""
import collections, os, random, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data as D

def main():
    bad = collections.Counter(); n = collections.Counter()
    for s in D.DEV:
        for d in D.load("standard", [s]):
            t = d["text"]
            for sp in d["fin"]:
                g = D.guarded(d, sp); v = t[sp.start:sp.end].strip()
                if sp.type == "DATE" and D._EXPIRY.fullmatch(v): n["expiry"] += 1; bad["expiry"] += not g
                if sp.type == "DATE" and D._BARE_NUM.fullmatch(v): n["bare_num"] += 1; bad["bare_num"] += not g
                if D._TAG_LEFT.search(t[max(0, sp.start - 3):sp.start]) and D._TAG_RIGHT.search(t[sp.end:sp.end + 3]): n["tag"] += 1; bad["tag"] += not g
                if sp.type in ("ADDRESS", "SECRET"): n["addr_secret"] += 1; bad["addr_secret"] += not g
    # FP-AUDIT-2 (b) items
    lab_dir = os.path.join(D.ROOT, "research/evals/fp-audit-2")
    for s in ["dev_work", "dev_work_hard", "dev_finance_v2", "dev_finance_hard", "dev_payments_struct"]:
        lp = os.path.join(lab_dir, f"lab_{s}.txt")
        if not os.path.exists(lp): continue
        labs = {int(l.split()[0]): l.split()[1] for l in open(lp) if l.strip()}
        docs = D.load("standard", [s]); fps = []
        for d in docs:
            gm = np.zeros(len(d["text"]) + 1, bool)
            for gg in d["gold"]: gm[gg["start"]:gg["end"]] = True
            for sp in d["fin"]:
                if not gm[sp.start:sp.end].any(): fps.append((d, sp))
        random.Random(20261220).shuffle(fps)
        for i, (d, sp) in enumerate(fps[:80]):
            if labs.get(i) == "b": n["audit2_b"] += 1; bad["audit2_b"] += not D.guarded(d, sp)
    ok = all(bad[k] == 0 for k in n)
    for k in sorted(n): print(f"{k:12s} findings {n[k]:6d} droppable {bad[k]}")
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
