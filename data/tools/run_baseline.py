"""Baseline the SHIPPED pipeline on synthetic eval sets; prints numbers only (never document text).

    python data/tools/run_baseline.py --mode standard data/eval/dev_work.jsonl data/eval/dev_finance_v2.jsonl

Detection is exactly bench/report.py's (_init/_run: redactd.pipeline.Pipeline.detect, then vault.redact); metrics are
bench/score.py (score_doc + aggregate) on raw gold and on policy-adjusted gold (bench/gold_policy.excluded), plus
per-doc-type direct recall, all-mentions entity recall (TAB-style, exact-string grouping) and the leak search (gold direct values still present in the redacted output).
Writes a JSON next to --out if given.
"""
import argparse, collections, json, os, sys, time
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "bench")); sys.path.insert(0, ROOT)
import report as R
from score import score_doc, aggregate
from gold_policy import excluded

def run_set(ex, path):
    rows = [json.loads(l) for l in open(path)]
    res = list(ex.map(R._run, rows, chunksize=4))
    out = {"docs": len(rows), "chars": sum(len(r["text"]) for r in rows)}
    for pol in (False, True):
        per = []; bytype = collections.defaultdict(list)
        for row, r in zip(rows, res):
            t = row["text"]; gold = [g for g in row["spans"] if not (pol and excluded(t[g["start"]:g["end"]], g["label"]))]
            sd = score_doc(t, gold, [tuple(p[:3]) for p in r["preds"]]); per.append(sd); bytype[row.get("doc_type", "?")].append(sd)
        out["policy" if pol else "raw"] = aggregate(per)
        if not pol: out["by_doc_type"] = {k: aggregate(v) for k, v in sorted(bytype.items())}
    out["gold_direct_in_output"] = sum(r["gold_direct_in_output"] for r in res); out["gold_direct_values"] = sum(r["gold_direct_values"] for r in res)
    out["docs_with_gold_direct_in_output"] = sum(1 for r in res if r["gold_direct_in_output"]); out["leak_check_failures"] = sum(r["leak_check"] for r in res)
    lk = collections.defaultdict(lambda: [0, 0, 0])
    for row, r in zip(rows, res):
        c = lk[row.get("doc_type", "?")]; c[0] += r["gold_direct_in_output"]; c[1] += r["gold_direct_values"]; c[2] += r["leak_check"]
    out["by_doc_type_leaks"] = {k: {"gold_direct_in_output": v[0], "gold_direct_values": v[1], "leak_check_failures": v[2]} for k, v in sorted(lk.items())}
    # recall per fine label (counts only)
    lab = collections.defaultdict(lambda: [0, 0, 0])
    for row, r in zip(rows, res):
        n = len(row["text"]); mask = [False] * (n + 1)
        for s, e, *_ in r["preds"]:
            for i in range(max(0, s), min(n, e)): mask[i] = True
        for g in row["spans"]:
            cov = sum(mask[g["start"]:g["end"]]) / (g["end"] - g["start"]); c = lab[(f'{g["role"]}:' if "role" in g else "") + f'{g["tier"]}:{g["label"]}']
            c[0] += 1; c[1] += cov >= .5; c[2] += cov >= .9
    if any("role" in g for row in rows for g in row["spans"]):
        # structured-payments packs: every gold span has role party|institution. Score both ways: all gold (current
        # policy) and party-only gold (institution values reclassified as not personal -> redacting them is an FP).
        rr = {}
        for role in ("party", "institution"):
            per = [score_doc(row["text"], [g for g in row["spans"] if g["role"] == role], [tuple(p[:3]) for p in r["preds"]]) for row, r in zip(rows, res)]
            rr[role] = aggregate(per)
        rr["party_only_gold"] = aggregate([score_doc(row["text"], [g for g in row["spans"] if g["role"] == "party"], [tuple(p[:3]) for p in r["preds"]]) for row, r in zip(rows, res)])
        red = {"direct": [0, 0], "indirect": [0, 0]}
        for row, r in zip(rows, res):
            n = len(row["text"]); mask = [False] * (n + 1)
            for s_, e_, *_ in r["preds"]:
                for i in range(max(0, s_), min(n, e_)): mask[i] = True
            for g in row["spans"]:
                if g["role"] == "institution":
                    c = red[g["tier"]]; c[0] += 1; c[1] += sum(mask[g["start"]:g["end"]]) / (g["end"] - g["start"]) >= .5
        rr["institution_redacted50"] = red; out["by_role"] = rr
    # all-mentions (TAB-style) entity recall now lives in bench/score.py (keys *_entity_recall_all, *_entities)
    out["entity_all_mentions"] = {k: {"entities": out["raw"][f"{k}_entities"], "mentions": out["raw"][f"{k}_n"], "recall": out["raw"][f"{k}_entity_recall_all"]}
                                  for k in ("direct", "indirect")}
    out["by_label"] = {k: {"n": v[0], "r50": round(v[1] / v[0], 4), "r90": round(v[2] / v[0], 4)} for k, v in sorted(lab.items())}
    out["ms_mean"] = sum(r["ms"] for r in res) / len(res)
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("sets", nargs="+"); ap.add_argument("--mode", default="standard")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 4); ap.add_argument("--out", default="")
    ap.add_argument("--md", default=""); ap.add_argument("--title", default="Baseline")
    a = ap.parse_args(); rep = {"mode": a.mode, "generated": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime()), "sets": {}}
    with ProcessPoolExecutor(a.workers, initializer=R._init, initargs=(a.mode, 1)) as ex:
        list(ex.map(R._warm, range(a.workers)))
        for p in a.sets:
            name = os.path.splitext(os.path.basename(p))[0]; rep["sets"][name] = s = run_set(ex, p)
            x = s["raw"]; print(f'{name}: direct {x["direct_recall50"]}/{x["direct_recall90"]} indirect {x["indirect_recall50"]}/{x["indirect_recall90"]} '
                                f'all-mentions-direct {s["entity_all_mentions"]["direct"]["recall"]} doc-direct {x["doc_direct_recall"]} charP {x["char_precision"]} spanP {x["span_precision"]} fp/1k {x["fp_per_1k_chars"]} type {x["type_accuracy"]}', flush=True)
    if a.out: json.dump(rep, open(a.out, "w"), indent=1)
    if a.md: open(a.md, "w").write(render(rep, a.title))

def pc(x): return "–" if x is None else f"{100 * x:.1f}"

def render(rep, title):
    L = [f"# {title}", "", f"Generated {rep['generated']} by `data/tools/run_baseline.py --mode {rep['mode']}` (shipped `redactd.pipeline.Pipeline`, "
         "metrics from `bench/score.py`). Numbers only; no document text. Recall @50/@90 = share of gold entities with ≥50% / ≥90% of their "
         "characters redacted. Doc-direct = share of documents with every direct identifier caught (@50). Char / span precision and FPs per "
         "1k chars count predictions outside any gold span. Type accuracy = coarse type of the covering prediction matches the gold label's.", "",
         "## Summary (raw gold)", "", "| Set | Docs | Direct n | Direct @50 | Direct @90 | Indirect n | Indirect @50 | Indirect @90 | Doc-direct | Char P | Span P | FP / 1k chars | Type acc | Over-redaction |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for n, s in rep["sets"].items():
        x = s["raw"]
        L.append(f'| {n} | {s["docs"]} | {x["direct_n"]} | {pc(x["direct_recall50"])} | {pc(x["direct_recall90"])} | {x["indirect_n"]} | {pc(x["indirect_recall50"])} | {pc(x["indirect_recall90"])} | '
                 f'{pc(x["doc_direct_recall"])} | {pc(x["char_precision"])} | {pc(x["span_precision"])} | {x["fp_per_1k_chars"]} | {pc(x["type_accuracy"])} | {x["over_redaction"]} |')
    L += ["", "## All-mentions entity recall (raw gold)", "", "Mentions grouped by exact string within a document (TAB-style lower bound; no co-reference across "
          "surface forms). An entity counts only if every mention is ≥50% masked.", "",
          "| Set | Direct entities | Direct mentions | Direct all-mentions recall | Indirect entities | Indirect all-mentions recall |", "|---|---:|---:|---:|---:|---:|"]
    for n, s in rep["sets"].items():
        e = s["entity_all_mentions"]
        L.append(f'| {n} | {e["direct"]["entities"]} | {e["direct"]["mentions"]} | {pc(e["direct"]["recall"])} | {e["indirect"]["entities"]} | {pc(e["indirect"]["recall"])} |')
    L += ["", "## Policy-adjusted gold (`bench/gold_policy.py`)", "", "| Set | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Doc-direct | Char P | Span P | FP / 1k chars |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for n, s in rep["sets"].items():
        x = s["policy"]
        L.append(f'| {n} | {pc(x["direct_recall50"])} | {pc(x["direct_recall90"])} | {pc(x["indirect_recall50"])} | {pc(x["indirect_recall90"])} | {pc(x["doc_direct_recall"])} | {pc(x["char_precision"])} | {pc(x["span_precision"])} | {x["fp_per_1k_chars"]} |')
    L += ["", "## Leak search", "", "| Set | Gold direct values still in output | of | Docs affected | leak_check failures |", "|---|---:|---:|---:|---:|"]
    for n, s in rep["sets"].items():
        L.append(f'| {n} | {s["gold_direct_in_output"]} | {s["gold_direct_values"]} | {s["docs_with_gold_direct_in_output"]} / {s["docs"]} | {s["leak_check_failures"]} |')
    rs = {n: s for n, s in rep["sets"].items() if "by_role" in s}
    if rs:
        L += ["", "## By role (structured-payments packs)", "", "Every gold span has role `party` (customer / counterparty slot) or `institution` (bank, agent, "
              "clearing, employer / payer slot). Recall per role is computed on that role's gold only.", "",
              "| Set | Role | Direct n | Direct @50 | Direct @90 | Direct all-mentions | Indirect n | Indirect @50 | Indirect @90 |", "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
        for n, s in rs.items():
            for role in ("party", "institution"):
                x = s["by_role"][role]
                L.append(f'| {n} | {role} | {x["direct_n"]} | {pc(x["direct_recall50"])} | {pc(x["direct_recall90"])} | {pc(x["direct_entity_recall_all"])} | {x["indirect_n"]} | {pc(x["indirect_recall50"])} | {pc(x["indirect_recall90"])} |')
        L += ["", "### Scored both ways", "", "*All gold* = today's taxonomy (institution identifiers are gold direct). *Party-only gold* = as if the owner "
              "rules institution values not personal: they leave the gold, and redacting them counts against precision.", "",
              "| Set | Gold | Direct @50 | Direct @90 | Doc-direct | Char P | Span P | FP / 1k chars | Institution spans redacted (direct) | (indirect) |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for n, s in rs.items():
            red = s["by_role"]["institution_redacted50"]
            for lab_, x in (("all", s["raw"]), ("party-only", s["by_role"]["party_only_gold"])):
                L.append(f'| {n} | {lab_} | {pc(x["direct_recall50"])} | {pc(x["direct_recall90"])} | {pc(x["doc_direct_recall"])} | {pc(x["char_precision"])} | {pc(x["span_precision"])} | {x["fp_per_1k_chars"]} | '
                         + (f'{red["direct"][1]} / {red["direct"][0]} | {red["indirect"][1]} / {red["indirect"][0]} |' if lab_ == "party-only" else "– | – |"))
    for n, s in rep["sets"].items():
        L += ["", f"## {n}: by document type (raw)", "", "| doc_type | Direct n | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | FP / 1k chars |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for k, x in s["by_doc_type"].items():
            L.append(f'| {k} | {x["direct_n"]} | {pc(x["direct_recall50"])} | {pc(x["direct_recall90"])} | {pc(x["indirect_recall50"])} | {pc(x["indirect_recall90"])} | {pc(x["char_precision"])} | {x["fp_per_1k_chars"]} |')
        L += ["", f"### {n}: recall by gold label", "", "| tier:label | n | @50 | @90 |", "|---|---:|---:|---:|"]
        L += [f'| {k} | {v["n"]} | {pc(v["r50"])} | {pc(v["r90"])} |' for k, v in s["by_label"].items()]
    return "\n".join(L) + "\n"

if __name__ == "__main__":
    main()
