// Bulk redaction: what turns a set of separately scanned documents into one consistent batch. Pure functions.
//  * a value found in one file is redacted in every file
//  * one value has one type, so it gets one placeholder, and one restore key opens every file
//  * the user keeps or redacts a value once, for the whole batch
//  * every output is leak-checked; a file that fails is not exported
import { applyTerms, leakCheck, mergeSpans, numbering, occurrencesMany, render } from "./redact.ts";
import type { OutputStyle, PiiType, Span } from "./types.ts";

export const MAX_FILES = 50, MAX_FILE_BYTES = 1_000_000, MAX_BATCH_CHARS = 20_000_000;
/** Types that identify someone wherever they appear. Dates, organisations and descriptions depend on context. */
const CARRIED = new Set<PiiType>(["NAME", "CONTACT", "ADDRESS", "GOV_ID", "FIN_ID", "SECRET", "NETWORK", "CUSTOM"]);
const LOW_SCORE = 0.7;

export interface ScannedDoc { id: number; name: string; text: string; spans: Span[] }
export interface BatchValue { value: string; type: PiiType; count: number; files: number; unsure: boolean }
export interface BatchDoc { id: number; name: string; text: string; spans: Span[]; carried: number }
export interface Batch { docs: BatchDoc[]; values: BatchValue[] }

const unsure = (s: Span) => s.score !== null && s.score !== undefined && s.score < LOW_SCORE && !(s.sources ?? []).includes("rules");
const valueOf = (text: string, s: Span) => text.slice(s.start, s.end);

export function buildBatch(input: ScannedDoc[], extraTerms: string[] = []): Batch {
  const own = input.map((d) => (extraTerms.length ? applyTerms(d.text, d.spans, extraTerms, []) : d.spans));
  const carry = new Map<string, PiiType>();
  input.forEach((d, i) => { for (const s of own[i]) { const v = valueOf(d.text, s); if (CARRIED.has(s.type) && v.length >= 4) carry.set(v, s.type); } });
  const needles = [...carry.keys()];
  const docs = input.map((d, i): BatchDoc => {
    const found = own[i], extra: Span[] = [];
    let k = 0, end = 0;   // both lists are ordered by start: `end` is the furthest point covered so far
    for (const [a, b, n] of occurrencesMany(d.text, needles)) {
      while (k < found.length && found[k].start <= a) end = Math.max(end, found[k++].end);
      if (end >= b) continue;
      extra.push({ start: a, end: b, type: carry.get(needles[n])!, source: "batch", score: null, label: "batch", why: ["found in another file of this batch"], sources: ["batch"] });
    }
    return { id: d.id, name: d.name, text: d.text, spans: extra.length ? mergeSpans(d.text, [...found, ...extra]) : found, carried: extra.length };
  });

  const stats = new Map<string, { types: Map<PiiType, number>; files: Set<number>; count: number; unsure: boolean }>();
  for (const d of docs) for (const s of d.spans) {
    const v = valueOf(d.text, s);
    let e = stats.get(v);
    if (!e) stats.set(v, (e = { types: new Map(), files: new Set(), count: 0, unsure: false }));
    e.types.set(s.type, (e.types.get(s.type) ?? 0) + 1); e.files.add(d.id); e.count++; e.unsure ||= unsure(s);
  }
  const values = [...stats].map(([value, e]): BatchValue => ({ value, count: e.count, files: e.files.size, unsure: e.unsure,
    type: [...e.types].sort((a, b) => b[1] - a[1])[0][0] })).sort((a, b) => a.type.localeCompare(b.type) || b.count - a.count || a.value.localeCompare(b.value));
  const type = new Map(values.map((v) => [v.value, v.type]));
  return { docs: docs.map((d) => ({ ...d, spans: d.spans.map((s) => ({ ...s, type: type.get(valueOf(d.text, s))! })) })), values };
}

export interface BatchOutput { id: number; name: string; output: string; redacted: number; leaks: string[]; boxes: { start: number; end: number; label: string }[] }

/** `kept` holds the values the user chose to leave visible. */
export function renderBatch(batch: Batch, kept: Set<string>, style: OutputStyle): { outputs: BatchOutput[]; vault: Record<string, string> } {
  const shared = numbering(batch.docs.map((d) => d.text));
  const carried = batch.values.filter((v) => CARRIED.has(v.type) && v.value.length >= 4 && !kept.has(v.value)).map((v) => v.value);
  const outputs = batch.docs.map((d): BatchOutput => {
    const accepted = d.spans.filter((s) => !kept.has(valueOf(d.text, s)));
    const r = render(d.text, accepted, style, shared);
    const placeholderOf = new Map(Object.entries(shared.vault).map(([p, v]) => [v, p]));
    const visible: [number, number][] = [];   // findings the user kept, in output coordinates: not leaks
    let delta = 0, k = 0;
    for (const s of d.spans) {
      if (kept.has(valueOf(d.text, s))) visible.push([s.start + delta, s.end + delta]);
      else { const m = r.marks[k++]; if (m) delta = m[1] - s.end; }
    }
    const leaks = leakCheck(r.output, [...carried, ...accepted.map((s) => valueOf(d.text, s))], visible);
    // where each replacement goes in the original text, for drawing onto a PDF
    const boxes = accepted.map((s) => ({ start: s.start, end: s.end, label: style === "block" ? "" : style === "label" ? `[${s.type}]` : placeholderOf.get(valueOf(d.text, s)) ?? "" }));
    return { id: d.id, name: d.name, output: r.output, redacted: accepted.length, leaks, boxes };
  });
  return { outputs, vault: style === "placeholder" ? shared.vault : {} };
}

/** Output file names. Numbered by default, because an original name often holds a person's name. */
export function outputNames(names: string[], numbered: boolean): string[] {
  const used = new Set<string>(), width = String(names.length).length < 2 ? 2 : String(names.length).length;
  return names.map((name, i) => {
    const file = name.split(/[\\/]/).pop() ?? "", dot = file.lastIndexOf(".");
    const raw = dot > 0 ? file.slice(dot + 1).toLowerCase() : "";
    const ext = !raw || ["docx", "msg"].includes(raw) ? "txt" : raw;
    const base = numbered ? `document-${String(i + 1).padStart(width, "0")}` : (dot > 0 ? file.slice(0, dot) : file) || "document";
    let out = `${base}-redacted.${ext}`;
    for (let n = 2; used.has(out.toLowerCase()); n++) out = `${base}-redacted-${n}.${ext}`;
    used.add(out.toLowerCase());
    return out;
  });
}

/** Counts only: the report never repeats a redacted value. */
export function batchReport(a: { outputs: BatchOutput[]; names: string[]; failed: { name: string; reason: string }[]; values: BatchValue[]; kept: Set<string>; date: Date }): string {
  const byType = new Map<PiiType, number>();
  for (const v of a.values) if (!a.kept.has(v.value)) byType.set(v.type, (byType.get(v.type) ?? 0) + 1);
  const lines = ["# redactd batch report", "", `Created ${a.date.toISOString()}`, "",
    "| File | Findings redacted | Status |", "|---|---:|---|",
    ...a.outputs.map((o, i) => `| ${a.names[i]} | ${o.redacted} | ${o.leaks.length ? "Held back: failed the leak check" : "Exported"} |`),
    ...a.failed.map((f) => `| ${f.name} | | Not processed: ${f.reason} |`),
    "", "## Different values redacted, by type", "", ...[...byType].map(([t, n]) => `* ${t}: ${n}`),
    "", "Automatic detection is not perfect. Review each file before you share it."];
  return lines.join("\n").replace(/\r/g, "") + "\n";
}
