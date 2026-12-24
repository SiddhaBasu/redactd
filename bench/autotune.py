"""Hands-off tuning on your own computer. No LLM, no cloud, no held-out data.

    python bench/autotune.py all        # gen -> cache -> search -> confirm -> report: the usual command
    python bench/autotune.py apply      # write an ACCEPTED proposal into the code (Python + browser export)
    python bench/autotune.py score      # score the code as it is now and log it (use after editing rules)
    python bench/autotune.py misses tune_work_hard   # what the tune split still misses, to guide rule edits

Steps (each also runs on its own):
  gen      Fresh synthetic documents from the five dev generators (data/tools/gen_*.py), with new seeds. Two splits:
           TUNE, which the search may use, and CONFIRM, which it never sees. --scale N gives N x 200 documents per
           pack per split (default 3). Only the dev value pools are used, so the held-out pools stay untouched.
  cache    Runs the models once per document. This is the slow part: it uses every CPU core and can be resumed.
           Rules are not cached. They re-run when documents are scored, so rule edits are measured without
           re-caching. The cache is rebuilt when the model files change.
  search   Coordinate search over per-model, per-type score thresholds (lexicon.THRESHOLDS) and "solo" thresholds
           for findings no other detector supports (lexicon.SOLO_THRESHOLDS). It starts from the shipped values.
           Recall comes first: a value is allowed only if no set loses more than the recall budget on either tier,
           and no entity type falls below 99% of its starting recall. Among allowed values the search maximises
           utility = 4 x direct recall + 2 x indirect recall + character precision (averaged over sets).
  confirm  Scores shipped vs proposed on the CONFIRM split and the regression suites, with the leak check (gold
           direct values still visible after redact()). The verdict is ACCEPT only if nothing regresses and the
           proposal helps.
  report   Writes bench/out/tune/REPORT.md and proposal.json. Nothing here prints document text.

Every run appends a one-line summary to bench/out/tune/history.jsonl, so progress over time is visible.
Held-out sets are refused everywhere. The CI gate (bench/gate.py) and the blind held-out evaluation stay the judges
before anything merges.
"""
from __future__ import annotations
import argparse, collections, datetime, glob, hashlib, importlib, json, os, re, subprocess, sys, time
from concurrent.futures import ProcessPoolExecutor
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE); sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, "data", "tools"))
import devtools, validate_eval
from redactd import lexicon as lex
from redactd.coarse import COARSE
from redactd.post import Options, finalize

OUT = os.path.join(ROOT, "bench", "out", "tune"); DATA = os.path.join(OUT, "data"); RAW = os.path.join(OUT, "raw")
PACKS = [  # (pack, generator module); seeds below never collide with the committed dev seeds (2026121x)
    ("work", "gen_work"), ("finance", "gen_finance"), ("work_hard", "gen_work_hard"),
    ("finance_hard", "gen_finance_hard"), ("payments", "gen_payments_struct")]
SEED0 = {"tune": 7_000_000, "confirm": 9_000_000}
TUNE_FIXED = devtools.DEV + ["dev_work", "dev_finance_v2", "dev_work_hard", "dev_finance_hard", "dev_payments_struct"]
CONFIRM_FIXED = ["eval_adversarial", "eval_medical_synthetic"]          # regression suites (not held-out)
TH_GRID = [0.0, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9]
SOLO_GRID = [0.0, 0.25, 0.3, 0.35, 0.4, 0.5, 0.6, 0.7, 0.8, 1.01]   # 1.01 = always drop when unsupported
W_DIRECT, W_INDIRECT = 4.0, 2.0
BUDGET = {"direct": 0.10, "indirect": 0.25}     # recall points a set may lose on a tier (search and confirm)
TYPE_FLOOR = 0.99                               # an entity type keeps >= 99% of its starting recall
MIN_GAIN = 0.05                                 # utility a change must add before the search takes it
MIN_VOLUME = 20                                 # skip (model, type) pairs with fewer findings than this: too noisy

def _heldout_guard(names):
    from report import ROLE
    bad = [n for n in names if ROLE.get(n) == "held-out"]
    assert not bad, f"refusing held-out sets: {bad}"

# ------------------------------------------------------------------ data
def set_path(name):
    p = os.path.join(DATA, f"{name}.jsonl")
    return p if os.path.exists(p) else os.path.join(ROOT, "data", "eval", f"{name}.jsonl")

def generated(split): return sorted(os.path.basename(p)[:-6] for p in glob.glob(os.path.join(DATA, f"{split}_*.jsonl")))
def tune_sets(): return [n for n in TUNE_FIXED if os.path.exists(set_path(n))] + generated("tune")
def confirm_sets(): return generated("confirm") + [n for n in CONFIRM_FIXED if os.path.exists(set_path(n))]
def rows_of(name): return [json.loads(l) for l in open(set_path(name), encoding="utf-8")]

def gen(scale):
    os.makedirs(DATA, exist_ok=True)
    for split, s0 in SEED0.items():
        for i, (pack, mod) in enumerate(PACKS):
            m = importlib.import_module(mod); rows = []
            for k in range(scale):
                seed = s0 + 1000 * i + k
                rows += m.build(seed=seed, prefix=f"{split}_{pack}_s{seed}")
            with open(os.path.join(DATA, f"{split}_{pack}.jsonl"), "w", encoding="utf-8") as f:
                for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
            n, errs = validate_eval.check(os.path.join(DATA, f"{split}_{pack}.jsonl"))
            assert not errs, f"generated {split}_{pack} failed validation: {errs}"
            print(f"gen   {split:7s} {pack:13s} {len(rows):5d} docs, valid", flush=True)

# ------------------------------------------------------------------ model cache
def fingerprint():
    """Model files + mode config. Cheap: size and the first/last MiB of each ONNX file."""
    h = hashlib.sha256()
    for p in sorted(glob.glob(os.path.join(ROOT, "browser", "models", "*", "onnx", "*.onnx"))):
        st = os.stat(p); h.update(f"{p}:{st.st_size}".encode())
        with open(p, "rb") as f:
            h.update(f.read(1 << 20)); f.seek(max(0, st.st_size - (1 << 20))); h.update(f.read())
    for k in sorted(os.environ):
        if k.startswith("REDACTD_") or k.endswith("_DIR"): h.update(f"{k}={os.environ[k]}".encode())
    return h.hexdigest()[:16]

def cache(names, workers):
    _heldout_guard(names); os.makedirs(RAW, exist_ok=True)
    fp = fingerprint(); fpp = os.path.join(RAW, "FINGERPRINT")
    if not os.path.exists(fpp) or open(fpp).read().strip() != fp:
        for p in glob.glob(os.path.join(RAW, "*.jsonl")): os.remove(p)
        open(fpp, "w").write(fp)
    todo = []
    for n in names:
        p = os.path.join(RAW, f"{n}.jsonl")
        have = {json.loads(l)["id"] for l in open(p)} if os.path.exists(p) else set()
        miss = [r for r in rows_of(n) if r["id"] not in have]
        if miss: todo.append((n, miss))
    total = sum(len(m) for _, m in todo)
    if not total: print("cache up to date", flush=True); return
    print(f"cache {total} documents on {workers} processes (models run once per document)", flush=True)
    t0, done = time.time(), 0
    with ProcessPoolExecutor(workers, initializer=devtools._init) as ex:
        for n, miss in todo:
            with open(os.path.join(RAW, f"{n}.jsonl"), "a") as f:
                for r in ex.map(devtools._raw, miss, chunksize=4):
                    f.write(json.dumps(r) + "\n"); done += 1
                    if done % 200 == 0:
                        rate = done / (time.time() - t0)
                        print(f"  {done}/{total}  {rate:.1f} docs/s  ~{(total - done) / rate / 60:.0f} min left", flush=True)
            print(f"cache {n} done", flush=True)

def load(names):
    """-> [(set_name, row, [Span])] for every document, in a fixed order."""
    out = []
    for n in names:
        rows = rows_of(n); p = os.path.join(RAW, f"{n}.jsonl")
        assert os.path.exists(p), f"no model cache for {n}: run `python bench/autotune.py cache`"
        by = {x["id"]: x for x in map(json.loads, open(p))}
        missing = [r["id"] for r in rows if r["id"] not in by]
        assert not missing, f"model cache for {n} is incomplete: run `python bench/autotune.py cache`"
        for r, sp in devtools.spans_from(rows, [by[r["id"]] for r in rows]): out.append((n, r, sp))
    return out

# ------------------------------------------------------------------ scoring
def doc_counts(name, row, spans, opts, leaks=False):
    text = row["text"]; n = len(text); fin = finalize(text, spans, opts); c = collections.Counter()
    m = np.zeros(n + 1, bool); gm = np.zeros(n + 1, bool)
    for s in fin: m[s.start:s.end] = True
    for g in row["spans"]: gm[g["start"]:g["end"]] = True
    c[(name, "pred")] += int(m.sum()); c[(name, "tp")] += int((m & gm).sum())
    for g in row["spans"]:
        cov = m[g["start"]:g["end"]].mean()
        for key in (g["tier"], COARSE.get(g["label"], "OTHER")):
            c[(name, key, "n")] += 1; c[(name, key, "r50")] += int(cov >= .5); c[(name, key, "r90")] += int(cov >= .9)
    if leaks:
        from redactd.vault import redact, leak_check
        out, vault = redact(text, [(s.start, s.end, s.type) for s in fin])
        direct = {text[g["start"]:g["end"]] for g in row["spans"] if g["tier"] == "direct"}
        c[(name, "direct_in_output")] += sum(1 for v in direct if len(v.strip()) >= 2 and v in out)
        c[(name, "leak_check")] += len(leak_check(out, vault))
    return c

def summary(tot, names):
    res = {}
    for n in names:
        r = {"precision": round(100 * tot[(n, "tp")] / max(1, tot[(n, "pred")]), 2)}
        keys = {k[1] for k in tot if k[0] == n and len(k) == 3}
        for k in keys:
            N = tot[(n, k, "n")]
            if N: r[k] = (N, round(100 * tot[(n, k, "r50")] / N, 2), round(100 * tot[(n, k, "r90")] / N, 2))
        for k in ("direct_in_output", "leak_check"):
            if (n, k) in tot: r[k] = tot[(n, k)]
        res[n] = r
    return res

def utility(s):
    u = []
    for r in s.values():
        d, i = r.get("direct", (0, 100, 100)), r.get("indirect", (0, 100, 100))
        u.append(W_DIRECT * (d[1] + d[2]) / 2 + W_INDIRECT * (i[1] + i[2]) / 2 + r["precision"])
    return sum(u) / max(1, len(u))

def feasible(base, cur):
    for n, b in base.items():
        c = cur[n]
        for k, v in b.items():
            if not isinstance(v, tuple): continue
            x = c.get(k, (0, 0.0, 0.0))
            if k in BUDGET:
                if x[1] < v[1] - BUDGET[k] or x[2] < v[2] - BUDGET[k]: return False
            elif x[1] < TYPE_FLOOR * v[1] or x[2] < TYPE_FLOOR * v[2]: return False
    return True

# ------------------------------------------------------------------ search (parallel over documents)
_DOCS = None
def _winit(names):
    global _DOCS
    _DOCS = load(names)

def _chunk(args):
    idx, th, solo = args; o = Options(thresholds=th, solo_thresholds=solo)
    return [doc_counts(*_DOCS[i], o) for i in idx]

def _set_key(th, solo, key, v):
    th = {s: dict(t) for s, t in th.items()}; solo = {s: dict(t) for s, t in solo.items()}
    kind, src, k = key; tab = th if kind == "th" else solo
    tab.setdefault(src, {})
    if v > 0: tab[src][k] = v
    else: tab[src].pop(k, None)
    return {s: t for s, t in th.items() if t}, {s: t for s, t in solo.items() if t}

def search(workers):
    names = tune_sets(); _heldout_guard(names)
    docs = load(names); th0 = json.loads(json.dumps(lex.THRESHOLDS)); solo0 = json.loads(json.dumps(lex.SOLO_THRESHOLDS))
    print(f"search over {len(docs)} documents in {len(names)} sets", flush=True)
    affected = collections.defaultdict(set); vol = collections.Counter()
    for i, (_, _, sp) in enumerate(docs):
        for s in sp:
            if s.score is None: continue
            for key in (("th", s.source, s.type), ("solo", s.source, s.label or "")):
                affected[key].add(i); vol[key] += 1
    th, solo = th0, solo0; t0 = time.time()
    with ProcessPoolExecutor(workers, initializer=_winit, initargs=(names,)) as ex:
        def run(idx, th, solo):
            idx = sorted(idx); step = max(1, len(idx) // (workers * 4))
            parts = [idx[a:a + step] for a in range(0, len(idx), step)]
            return dict(zip(idx, [c for part in ex.map(_chunk, [(p, th, solo) for p in parts]) for c in part]))
        per = run(range(len(docs)), th, solo); tot = sum(per.values(), collections.Counter())
        base = summary(tot, names); best_u = utility(base)
        print(f"start utility {best_u:.2f}  ({time.time() - t0:.0f}s per full pass)", flush=True)
        changes = []
        for rnd in range(2):
            moved = False
            for key, _ in vol.most_common():
                tab = th if key[0] == "th" else solo
                curv = tab.get(key[1], {}).get(key[2], 0.0); grid = TH_GRID if key[0] == "th" else SOLO_GRID
                idx = affected[key]; old = sum((per[i] for i in idx), collections.Counter()); pick = None
                if vol[key] < MIN_VOLUME: continue
                # raising a threshold only removes findings, so stop at the first value that breaks a recall floor
                for direction in ([v for v in grid if v > curv], [v for v in reversed(grid) if v < curv]):
                    for v in direction:
                        t2, s2 = _set_key(th, solo, key, v); new = run(idx, t2, s2)
                        cand = tot - old + sum(new.values(), collections.Counter())
                        for k in tot:             # Counter subtraction drops zeros; keep keys so summaries align
                            cand.setdefault(k, 0)
                        s = summary(cand, names); u = utility(s)
                        if not feasible(base, s):
                            if v > curv: break
                            continue
                        if u > best_u + MIN_GAIN and (pick is None or u > pick[0]): pick = (u, v, t2, s2, new, cand)
                if pick:
                    u, v, th, solo, new, tot = pick; per.update(new); moved = True
                    changes.append({"round": rnd + 1, "table": "THRESHOLDS" if key[0] == "th" else "SOLO_THRESHOLDS",
                                    "source": key[1], "key": key[2], "from": curv, "to": v, "utility": round(u, 3)})
                    print(f"  {changes[-1]['table']:15s} {key[1]:9s} {key[2]:22s} {curv:.2f} -> {v:.2f}   utility {best_u:.2f} -> {u:.2f}", flush=True)
                    best_u = u
            if not moved: break
    final = summary(tot, names)
    prop = {"created": datetime.datetime.now().isoformat(timespec="seconds"), "commit": _commit(), "fingerprint": fingerprint(),
            "thresholds": th, "solo_thresholds": solo, "shipped": {"thresholds": th0, "solo_thresholds": solo0},
            "changes": changes, "tune": {"sets": names, "before": base, "after": final,
                                         "utility": [round(utility(base), 3), round(best_u, 3)]}}
    os.makedirs(OUT, exist_ok=True); json.dump(prop, open(os.path.join(OUT, "proposal.json"), "w"), indent=1)
    print(f"search done in {(time.time() - t0) / 60:.1f} min: {len(changes)} change(s)", flush=True)
    return prop

# ------------------------------------------------------------------ confirm, report, history
def _score_sets(names, opts, workers):
    docs = load(names)
    with ProcessPoolExecutor(workers) as ex:
        cs = ex.map(_score_one, [(n, r, sp, opts) for n, r, sp in docs], chunksize=16)
        tot = sum(cs, collections.Counter())
    return summary(tot, names)

def _score_one(a): return doc_counts(*a, leaks=True)

def confirm(workers):
    prop = json.load(open(os.path.join(OUT, "proposal.json")))
    names = confirm_sets(); _heldout_guard(names)
    ship = Options(thresholds=prop["shipped"]["thresholds"], solo_thresholds=prop["shipped"]["solo_thresholds"])
    new = Options(thresholds=prop["thresholds"], solo_thresholds=prop["solo_thresholds"])
    b, a = _score_sets(names, ship, workers), _score_sets(names, new, workers)
    why = []
    for n in names:
        for tier, budget in BUDGET.items():
            if tier in b[n] and (a[n][tier][1] < b[n][tier][1] - budget or a[n][tier][2] < b[n][tier][2] - budget):
                why.append(f"{n}: {tier} recall falls more than {budget} pt")
        for k in ("direct_in_output", "leak_check"):
            if a[n].get(k, 0) > b[n].get(k, 0): why.append(f"{n}: {k} {b[n].get(k, 0)} -> {a[n][k]}")
    dp = np.mean([a[n]["precision"] - b[n]["precision"] for n in names])
    dr = np.mean([a[n].get("direct", (0, 0, 0))[2] - b[n].get("direct", (0, 0, 0))[2] for n in names])
    if not prop["changes"]: verdict = "NO CHANGE"; why = ["the search found nothing that beats the shipped values"]
    elif why: verdict = "REJECT"
    elif dp < 0.2 and dr < 0.1: verdict = "REJECT"; why = [f"too small to matter: precision {dp:+.2f}, direct recall {dr:+.2f} pt"]
    else: verdict = "ACCEPT"
    prop["confirm"] = {"sets": names, "shipped": b, "proposed": a, "verdict": verdict, "why": why,
                       "mean_precision_gain": round(float(dp), 3), "mean_direct_r90_gain": round(float(dr), 3)}
    json.dump(prop, open(os.path.join(OUT, "proposal.json"), "w"), indent=1)
    print(f"confirm: {verdict}" + ("".join(f"\n  - {w}" for w in why)), flush=True)
    return prop

def _fmt(r, k):
    v = r.get(k)
    return "–" if v is None else f"{v[1]:.1f} / {v[2]:.1f}"

def report(prop):
    L = [f"# Autotune report", "", f"Created {prop['created']} at commit `{prop['commit']}` (models `{prop['fingerprint']}`).", ""]
    c = prop.get("confirm")
    if c:
        L += [f"**Verdict: {c['verdict']}**" + (": " + "; ".join(c["why"]) if c["why"] else ""), "",
              f"On documents the search never saw: mean precision {c['mean_precision_gain']:+.2f} pt, "
              f"mean direct recall (90% coverage) {c['mean_direct_r90_gain']:+.2f} pt.", ""]
        if c["verdict"] == "ACCEPT": L += ["Apply it with `python bench/autotune.py apply`, then run the tests and the gate (see docs/TUNING.md).", ""]
    L += ["## Changes", ""]
    L += ["| table | model | type / label | from | to |", "|---|---|---|---:|---:|"] + \
         [f"| {x['table']} | {x['source']} | {x['key']} | {x['from']:.2f} | {x['to']:.2f} |" for x in prop["changes"]] if prop["changes"] else ["None."]
    def table(title, names, before, after, leaks):
        T = ["", f"## {title}", "", "Recall is entity recall at ≥50% / ≥90% character coverage. Precision is character precision.", "",
             "| set | entities | direct before | direct after | indirect before | indirect after | precision before | precision after |"
             + (" direct in output before | after |" if leaks else ""),
             "|---|---:|---|---|---|---|---:|---:|" + ("---:|---:|" if leaks else "")]
        for n in names:
            b, a = before[n], after[n]; N = sum(v[0] for k, v in b.items() if k in ("direct", "indirect"))
            T.append(f"| {n} | {N} | {_fmt(b, 'direct')} | {_fmt(a, 'direct')} | {_fmt(b, 'indirect')} | {_fmt(a, 'indirect')} | "
                     f"{b['precision']:.1f} | {a['precision']:.1f} |" + (f" {b.get('direct_in_output', 0)} | {a.get('direct_in_output', 0)} |" if leaks else ""))
        return T
    if c: L += table("Confirm split (never searched)", c["sets"], c["shipped"], c["proposed"], True)
    L += table("Tune split (searched: optimistic)", prop["tune"]["sets"], prop["tune"]["before"], prop["tune"]["after"], False)
    L += ["", "The synthetic packs share templates with the committed dev sets, so these numbers are optimistic. The CI gate",
          "and the blind held-out evaluation decide whether a change ships."]
    p = os.path.join(OUT, "REPORT.md"); open(p, "w", encoding="utf-8").write("\n".join(L) + "\n"); print("wrote", os.path.relpath(p, ROOT))

def _commit():
    try: return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError: return "?"

def log_history(kind, s):
    agg = lambda k, j: round(float(np.mean([r[k][j] for r in s.values() if k in r])), 2) if any(k in r for r in s.values()) else None
    row = {"when": datetime.datetime.now().isoformat(timespec="seconds"), "kind": kind, "commit": _commit(), "sets": len(s),
           "direct_r50": agg("direct", 1), "direct_r90": agg("direct", 2), "indirect_r90": agg("indirect", 2),
           "precision": round(float(np.mean([r["precision"] for r in s.values()])), 2),
           "direct_in_output": sum(r.get("direct_in_output", 0) for r in s.values())}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "history.jsonl"), "a") as f: f.write(json.dumps(row) + "\n")
    return row

def score(workers):
    names = tune_sets() + confirm_sets(); _heldout_guard(names); cache(names, workers)
    s = _score_sets(names, Options(), workers)
    print(f"{'set':34s} {'direct r50/r90':>16s} {'indirect r50/r90':>17s} {'prec':>6s} {'in out':>6s}")
    for n, r in s.items():
        print(f"{n:34s} {_fmt(r, 'direct'):>16s} {_fmt(r, 'indirect'):>17s} {r['precision']:6.1f} {r.get('direct_in_output', 0):6d}")
    prev = [json.loads(l) for l in open(os.path.join(OUT, "history.jsonl"))] if os.path.exists(os.path.join(OUT, "history.jsonl")) else []
    row = log_history("score", s); last = next((p for p in reversed(prev) if p["sets"] == row["sets"]), None)
    if last:
        print("vs last run " + last["when"] + ": " + ", ".join(f"{k} {row[k] - last[k]:+.2f}" for k in
              ("direct_r50", "direct_r90", "indirect_r90", "precision") if row[k] is not None and last.get(k) is not None)
              + f", direct in output {last['direct_in_output']} -> {row['direct_in_output']}")

def misses(names, top):
    """Most common missed gold values and false positives on TUNE sets (synthetic or dev: safe to read). The confirm
    split is never shown, so it stays a fair check."""
    allowed = set(tune_sets()); bad = [n for n in names if n not in allowed]
    assert not bad, f"misses only reads tune sets (confirm stays unseen): {bad}"
    mc, fc, lc = collections.Counter(), collections.Counter(), collections.Counter()
    for n, row, sp in load(names):
        text = row["text"]; fin = finalize(text, sp, Options()); m = np.zeros(len(text) + 1, bool); gm = np.zeros(len(text) + 1, bool)
        for x in fin: m[x.start:x.end] = True
        for g in row["spans"]:
            gm[g["start"]:g["end"]] = True
            if m[g["start"]:g["end"]].mean() < 0.9:
                kind = row.get("doc_type") or row.get("domain", "")
                mc[(g["tier"], g["label"], kind, text[g["start"]:g["end"]][:50])] += 1; lc[(g["tier"], g["label"], kind)] += 1
        for x in fin:
            if gm[x.start:x.end].mean() < 0.5: fc[(x.type, "+".join(x.sources), text[x.start:x.end][:40])] += 1
    print("missed (tier, label, document type): count"); [print(f"  {v:4d}  {k}") for k, v in lc.most_common(top)]
    print("\nmissed values"); [print(f"  {v:4d}  {k}") for k, v in mc.most_common(top)]
    print("\nfalse positives (type, detectors, text)"); [print(f"  {v:4d}  {k}") for k, v in fc.most_common(top)]

def apply(force):
    prop = json.load(open(os.path.join(OUT, "proposal.json"))); v = prop.get("confirm", {}).get("verdict")
    if v != "ACCEPT" and not force: sys.exit(f"verdict is {v}: not applying (use --force to override)")
    p = os.path.join(ROOT, "redactd", "lexicon.py"); s = open(p, encoding="utf-8").read()
    for name, val in (("THRESHOLDS", prop["thresholds"]), ("SOLO_THRESHOLDS", prop["solo_thresholds"])):
        s, k = re.subn(rf"^{name}: dict = .*$", f"{name}: dict = " + json.dumps(val, sort_keys=True), s, flags=re.M)
        assert k == 1, f"could not find {name} in lexicon.py"
    open(p, "w", encoding="utf-8").write(s)
    subprocess.run([sys.executable, "-m", "redactd.rules", "--export"], cwd=ROOT, check=True)
    print("wrote THRESHOLDS and SOLO_THRESHOLDS to redactd/lexicon.py and refreshed apps/web/lib/rules.generated.json\n"
          "next: python -m pytest -q tests && python bench/gate.py   (see docs/TUNING.md)")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["all", "gen", "cache", "search", "confirm", "report", "score", "misses", "apply"])
    ap.add_argument("sets", nargs="*", help="for misses: tune sets to read (default: all generated tune sets)")
    ap.add_argument("--top", type=int, default=25)
    ap.add_argument("--scale", type=int, default=3, help="x 200 generated documents per pack per split (default 3)")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4)
    ap.add_argument("--force", action="store_true", help="apply even if the verdict is not ACCEPT")
    a = ap.parse_args()
    if a.cmd in ("all", "gen"): gen(a.scale)
    if a.cmd in ("all", "cache"): cache(tune_sets() + confirm_sets(), a.workers)
    if a.cmd in ("all", "search"): search(a.workers)
    if a.cmd in ("all", "confirm"): prop = confirm(a.workers); log_history("autotune", prop["confirm"]["proposed"])
    if a.cmd in ("all", "report"): report(json.load(open(os.path.join(OUT, "proposal.json"))))
    if a.cmd == "score": score(a.workers)
    if a.cmd == "misses": misses(a.sets or generated("tune"), a.top)
    if a.cmd == "apply": apply(a.force)
