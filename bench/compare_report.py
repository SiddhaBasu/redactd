"""Render bench/out/compare.jsonl (written by bench/compare.py) as a Markdown table: bench/out/compare.md.
The last row per (tool, set) wins, so re-running one tool replaces its numbers."""
from __future__ import annotations
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SETS = ["eval_gretel_fin_holdout", "eval_nemotron_fin_structured", "eval_gretel_en", "eval_nemotron_med"]
NAMES = {"presidio": "Presidio (spaCy lg + recognizers)", "gliner_knowledgator": "GLiNER-PII base (knowledgator)",
         "gliner_nvidia": "GLiNER-PII (NVIDIA)", "gliner_urchade": "GLiNER multi-PII (urchade)",
         "gliner_gretel": "GLiNER bi-large (Gretel)", "openmed_base": "OpenMed PII (base)",
         "redactd_fast": "redactd Fast (rules)", "redactd_standard": "redactd Standard", "redactd_thorough": "redactd Thorough"}

def pct(x): return "–" if x is None else f"{100 * x:.1f}"

def main(path=os.path.join(HERE, "out", "compare.jsonl")):
    rows = {}
    for l in open(path):
        r = json.loads(l); rows[(r["tool"], r["set"])] = r
    tools = list(dict.fromkeys(t for t, _ in rows))
    out = ["# redactd vs other PII detectors", "",
           "100 documents per held-out set (none used for tuning). Recall: share of gold entities with at least 50% of",
           "their characters redacted (direct identifiers / indirect identifiers). Precision, recall and F1 are per",
           "character. Speed: ms per 1,000 characters on 2 CPU threads. hard20: 20 hand-written adversarial cases",
           "(seen during development, so not a held-out number).", ""]
    hdr = "| Tool | Direct recall | Indirect recall | Char precision | Char recall | Char F1 | ms / 1k chars | hard20 caught (higher better) | hard20 traps wrongly redacted (lower better) |"
    out += [hdr, "|" + "---|" * 9]
    for t in tools:
        per = [rows[(t, s)] for s in SETS if (t, s) in rows]
        if not per: continue
        def avg(k):
            v = [r[k] for r in per if r.get(k) is not None]; return sum(v) / len(v) if v else None
        def wavg(k, n):
            num = sum(r[k] * r[n] for r in per if r.get(k) is not None); den = sum(r[n] for r in per if r.get(k) is not None)
            return num / den if den else None
        h = rows.get((t, "hard20"), {})
        out.append(f"| {NAMES.get(t, t)} | {pct(wavg('direct_recall50', 'direct_n'))} | {pct(wavg('indirect_recall50', 'indirect_n'))} | "
                   f"{pct(avg('char_precision'))} | {pct(avg('char_recall'))} | {pct(avg('char_f1'))} | {avg('ms_per_1k_chars') or 0:.0f} | "
                   f"{h.get('caught', '–')}/{h.get('n', '–')} | {h.get('traps', '–')}/{h.get('n_traps', '–')} |")
    out += ["", "Recall columns pool all four sets (weighted by entity count); precision/recall/F1/speed are the mean of the four.", "",
            "## Per set", ""]
    for s in SETS:
        out += [f"### {s}", "", "| Tool | Direct @50 | Direct @90 | Indirect @50 | Indirect @90 | Char P | Char R | Char F1 |", "|" + "---|" * 8]
        for t in tools:
            r = rows.get((t, s))
            if r: out.append(f"| {NAMES.get(t, t)} | {pct(r['direct_recall50'])} | {pct(r['direct_recall90'])} | {pct(r['indirect_recall50'])} | "
                             f"{pct(r['indirect_recall90'])} | {pct(r['char_precision'])} | {pct(r['char_recall'])} | {pct(r['char_f1'])} |")
        out.append("")
    dst = os.path.join(HERE, "out", "compare.md"); open(dst, "w").write("\n".join(out) + "\n"); print("\n".join(out))

if __name__ == "__main__":
    main(*sys.argv[1:])
