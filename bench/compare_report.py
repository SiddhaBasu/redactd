"""Render bench/out/compare.jsonl (written by bench/compare.py) as a Markdown table: bench/out/compare.md.
The last row per (tool, set) wins, so re-running one tool replaces its numbers."""
from __future__ import annotations
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SETS = ["eval_gretel_fin_holdout", "eval_nemotron_fin_structured", "eval_gretel_en", "eval_nemotron_med"]
NAMES = {"presidio": "Presidio (spaCy lg + recognizers)", "gliner_knowledgator": "GLiNER-PII base (knowledgator)",
         "gliner_nvidia": "GLiNER-PII (NVIDIA)", "gliner_urchade": "GLiNER multi-PII (urchade)",
         "gliner_gretel": "GLiNER bi-large (Gretel)", "openmed_base": "OpenMed PII (base)",
         "redactd_fast": "redactd Fast (rules)", "redactd_standard": "redactd Standard", "redactd_thorough": "redactd Thorough", "redactd_standard_prefilter": "redactd Standard, before the false-positive filter", "redactd_thorough_prefilter": "redactd Thorough, before the false-positive filter"}

def pct(x): return "–" if x is None else f"{100 * x:.1f}"
def num(x, d): return "–" if x is None else f"{x:.{d}f}"

def main(path=os.path.join(HERE, "out", "compare.jsonl")):
    rows = {}
    for l in open(path):
        r = json.loads(l); rows[(r["tool"], r["set"])] = r
    tools = list(dict.fromkeys(t for t, _ in rows))
    out = ["# redactd vs other PII detectors", "",
           "100 documents per held-out set (none used for tuning). Recall: share of gold entities with at least 50% of",
           "their characters redacted (direct identifiers / indirect identifiers). Precision, recall and F1 are per",
           "character. Speed: ms per 1,000 characters on 4 CPU threads (this cloud container). hard20: 20 hand-written adversarial cases",
           "(seen during development, so not a held-out number).", ""]
    def stats(t):
        per = [rows[(t, s)] for s in SETS if (t, s) in rows]
        def wavg(k, n):
            v = [(r[k], r[n]) for r in per if r.get(k) is not None and r.get(n)]
            return sum(x * w for x, w in v) / sum(w for _, w in v) if v else None
        def avg(k):
            v = [r[k] for r in per if r.get(k) is not None]; return sum(v) / len(v) if v else None
        return per, wavg, avg
    tables = [
        ("Recall: did anything private get through? (higher is better)",
         ["Direct recall", "Direct recall, full coverage", "Indirect recall", "Docs with no direct miss", "Docs with no miss at all"],
         lambda w, a: [pct(w("direct_recall50", "direct_n")), pct(w("direct_recall90", "direct_n")), pct(w("indirect_recall50", "indirect_n")),
                       pct(a("doc_direct_recall")), pct(a("doc_all_recall"))]),
        ("Over-redaction: how much harmless text was blacked out? (lower FP and over-redaction, higher precision is better)",
         ["Char precision", "Span precision", "False-positive redactions per 1k chars", "Over-redaction (redacted ÷ needed)"],
         lambda w, a: [pct(a("char_precision")), pct(a("span_precision")), num(a("fp_per_1k_chars"), 2), num(a("over_redaction"), 2)]),
        ("Combined, labels and cost",
         ["Char recall", "Char F1", "Char F2 (recall ×2)", "Type accuracy", "ms / 1k chars"],
         lambda w, a: [pct(a("char_recall")), pct(a("char_f1")), pct(a("char_f2")), pct(a("type_accuracy")), num(a("ms_per_1k_chars"), 0)]),
    ]
    for title, cols, fn in tables:
        out += [f"## {title}", "", "| Tool | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 1)]
        for t in tools:
            per, w, a = stats(t)
            if per: out.append(f"| {NAMES.get(t, t)} | " + " | ".join(fn(w, a)) + " |")
        out.append("")
    out += ["## Hard cases (20 hand-written adversarial texts; seen during development)", "",
            "| Tool | Must-redact caught | Traps wrongly redacted | False-positive redactions |", "|---|---|---|---|"]
    for t in tools:
        h = rows.get((t, "hard20"))
        if h: out.append(f"| {NAMES.get(t, t)} | {h['caught']}/{h['n']} | {h['traps']}/{h['n_traps']} | {h['fp_spans']} |")
    out += ["Entity recall columns pool all four sets (weighted by entity count); every other column is the mean of the four sets.", "",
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
