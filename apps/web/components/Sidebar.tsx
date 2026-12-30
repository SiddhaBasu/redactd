"use client";
// Review aids: every value grouped by category with a checkbox, the doubtful ones in their own list, and bulk
// actions per category.
import { useMemo, useState } from "react";
import { TYPE_INFO, TYPES } from "../lib/labels";
import { countsByType } from "../lib/review";
import type { PiiType, ReviewSpan } from "../lib/types";
import { typeClass } from "./ui";

type Tab = "values" | "doubts" | "types";
interface Props {
  text: string; spans: ReviewSpan[]; hidden: Set<PiiType>; doubts: Map<string, string>; dimSure: boolean;
  onDimSure: (v: boolean) => void; onFocus: (id: number) => void; onKeepDoubts: () => void;
  onType: (t: PiiType, accepted: boolean) => void; onHide: (t: PiiType) => void; onValue: (value: string, accepted: boolean) => void; onAll: (accepted: boolean) => void;
}
const clip = (v: string, n = 34) => { const s = v.replace(/\s+/g, " "); return s.length > n ? s.slice(0, n - 1) + "…" : s; };
interface Value { value: string; type: PiiType; n: number; on: number; first: number }
const SHOWN = 300;

export function Sidebar(p: Props) {
  const [tab, setTab] = useState<Tab>("values");
  const [q, setQ] = useState("");
  const counts = useMemo(() => countsByType(p.spans), [p.spans]);
  const values = useMemo(() => {
    const m = new Map<string, Value>();
    for (const s of p.spans) {
      const v = p.text.slice(s.start, s.end);
      const x = m.get(v) ?? { value: v, type: s.type, n: 0, on: 0, first: s.id };
      x.n++; if (s.accepted) x.on++; m.set(v, x);
    }
    return [...m.values()].sort((a, b) => TYPES.indexOf(a.type) - TYPES.indexOf(b.type) || b.n - a.n || a.first - b.first);
  }, [p.spans, p.text]);
  const shown = useMemo(() => { const k = q.trim().toLowerCase(); return (k ? values.filter((v) => v.value.toLowerCase().includes(k)) : values).slice(0, SHOWN); }, [values, q]);
  const doubtful = useMemo(() => values.filter((v) => p.doubts.has(v.value)), [values, p.doubts]);
  const tabs: { id: Tab; label: string }[] = [{ id: "values", label: `Findings (${values.length})` }, { id: "doubts", label: `Check these (${doubtful.length})` }, { id: "types", label: "Categories" }];
  const row = (v: Value, note?: string) => (
    <li key={v.value} className="flex items-start gap-2 py-0.5">
      <input type="checkbox" className="mt-0.5 h-4 w-4 flex-none" aria-label={`Redact ${clip(v.value, 60)}`} checked={v.on === v.n}
        ref={(el) => { if (el) el.indeterminate = v.on > 0 && v.on < v.n; }} onChange={(e) => p.onValue(v.value, e.target.checked)} />
      <button type="button" className="min-w-0 flex-1 text-left" onClick={() => p.onFocus(v.first)} title="Show in the document">
        <span className={`mono block truncate text-xs ${v.on ? "" : "line-through muted"}`}>{clip(v.value, 40)}</span>
        {note && <span className="block text-xs muted">{note}</span>}
      </button>
      {v.n > 1 && <span className="mono text-xs muted">×{v.n}</span>}
    </li>
  );

  return (
    <aside className="card flex min-h-0 min-w-0 flex-1 flex-col overflow-hidden text-sm" aria-label="Review tools">
      <div role="tablist" aria-label="Review tools" className="flex border-b" style={{ borderColor: "var(--border)" }}>
        {tabs.map((t) => (
          <button key={t.id} role="tab" type="button" id={`tab-${t.id}`} aria-selected={tab === t.id} aria-controls={`panel-${t.id}`} onClick={() => setTab(t.id)}
            className="flex-1 px-2 py-2 text-xs font-semibold" style={tab === t.id ? { boxShadow: "inset 0 -2px 0 var(--accent)" } : { color: "var(--muted)" }}>{t.label}</button>
        ))}
      </div>

      {tab === "values" && (
        <div role="tabpanel" id="panel-values" aria-labelledby="tab-values" className="flex min-h-0 flex-col p-3">
          <label htmlFor="vfilter" className="sr-only">Filter values</label>
          <input id="vfilter" className="input" placeholder="Filter…" value={q} onChange={(e) => setQ(e.target.value)} />
          <p className="mt-2 text-xs muted">Ticked values are redacted everywhere they appear.</p>
          <ul className="mt-1 min-h-0 flex-1 overflow-auto" aria-label="Distinct values">
            {shown.map((v, i) => [
              v.type !== shown[i - 1]?.type && <li key={`h-${v.type}`} className="flex items-center gap-1.5 pt-2 text-xs font-semibold"><span className={`swatch ${typeClass(v.type)}`} aria-hidden="true" />{TYPE_INFO[v.type].label}</li>,
              row(v),
            ])}
            {!values.length && <li className="muted">No findings. Select text in the document and press “Redact selection”.</li>}
            {values.length > shown.length && <li className="muted text-xs">Showing {shown.length} of {values.length}. Filter to narrow.</li>}
          </ul>
        </div>
      )}

      {tab === "doubts" && (
        <div role="tabpanel" id="panel-doubts" aria-labelledby="tab-doubts" className="flex min-h-0 flex-col p-3">
          <p className="text-xs muted">These may not need hiding. Untick the ones that can stay visible.</p>
          <div className="mt-2 flex flex-wrap items-center gap-2">
            <button type="button" className="btn btn-sm" onClick={p.onKeepDoubts} disabled={!doubtful.some((v) => v.on)}>Keep all visible</button>
            <label className="flex items-center gap-1.5 text-xs"><input type="checkbox" checked={p.dimSure} onChange={(e) => p.onDimSure(e.target.checked)} className="h-4 w-4" /> Dim the rest</label>
          </div>
          <ul className="mt-2 min-h-0 flex-1 overflow-auto" aria-label="Doubtful values">
            {doubtful.slice(0, SHOWN).map((v) => row(v, p.doubts.get(v.value)))}
            {!doubtful.length && <li className="muted">Nothing looks doubtful.</li>}
          </ul>
        </div>
      )}

      {tab === "types" && (
        <div role="tabpanel" id="panel-types" aria-labelledby="tab-types" className="space-y-1 overflow-auto p-3">
          <div className="mb-2 flex gap-2">
            <button type="button" className="btn btn-sm flex-1" onClick={() => p.onAll(true)}>Redact all</button>
            <button type="button" className="btn btn-sm flex-1" onClick={() => p.onAll(false)}>Keep all</button>
          </div>
          {TYPES.filter((t) => counts[t]).map((t) => {
            const c = counts[t]!, all = c.on === c.n, none = c.on === 0;
            return (
              <div key={t} className="flex items-center gap-2 py-0.5">
                <input type="checkbox" id={`type-${t}`} checked={all} ref={(el) => { if (el) el.indeterminate = !all && !none; }} onChange={(e) => p.onType(t, e.target.checked)} className="h-4 w-4" />
                <span className={`swatch ${typeClass(t)}`} aria-hidden="true" />
                <label htmlFor={`type-${t}`} className="flex-1 cursor-pointer" title={TYPE_INFO[t].description}>{TYPE_INFO[t].label}</label>
                <span className="mono text-xs muted" aria-label={`${c.on} of ${c.n} redacted`}>{c.on}/{c.n}</span>
                <button type="button" className="btn btn-ghost btn-sm" aria-pressed={p.hidden.has(t)} onClick={() => p.onHide(t)} aria-label={`${p.hidden.has(t) ? "Show" : "Hide"} ${TYPE_INFO[t].label} highlights`}>{p.hidden.has(t) ? "show" : "hide"}</button>
              </div>
            );
          })}
          {!p.spans.length && <p className="muted">No findings. Select text in the document and press “Redact selection”, or press <span className="kbd">/</span> to search.</p>}
          <p className="pt-2 text-xs muted">Direct identifiers (names, contact details, IDs) point to a person or account on their own. Dates, organisations and demographics identify someone in combination.</p>
        </div>
      )}

    </aside>
  );
}
