"use client";
// Virtualised document viewer (task D1). Only the rows in view are in the DOM, so a 1 MB document with ~10k
// findings scrolls smoothly. Rows are fixed height and soft-wrapped at a measured column count (lib/layout.ts),
// which keeps every finding at its exact character offsets.
//
// Accessibility: the viewer is one tab stop. j/k (or arrows) move a virtual focus between findings; the focused
// finding is announced through aria-activedescendant and described in the popover (role="status").
import { forwardRef, memo, useCallback, useEffect, useImperativeHandle, useLayoutEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode } from "react";
import { firstSpanAfter, rowAt, wrapRows, type Metrics, type Rows } from "../lib/layout";
import { SOURCE_NAMES, TYPE_INFO, TYPES } from "../lib/labels";
import type { PiiType, ReviewSpan } from "../lib/types";
import { typeClass } from "./ui";
import { usePeek } from "./Peek";

export const ROW_H = 24;
const PAD_X = 12, OVERSCAN = 12, POP_W = 340;

export interface ViewerHandle { scrollToSpan: (id: number) => void; focus: () => void; rows: () => Rows | null; selection: () => { start: number; end: number } | null }
interface Props {
  text: string; spans: ReviewSpan[]; focus: number; mode: "review" | "diff" | "output";
  /** replacement string per span id (diff mode / output preview) */
  replacements?: string[];
  hidden: Set<PiiType>; dim?: (s: ReviewSpan) => boolean;
  onFocus: (id: number) => void; onToggle: (id: number) => void; onToggleValue: (id: number) => void; onRetype: (id: number, t: PiiType) => void; onRemove: (id: number) => void;
  sameValueCount: (id: number) => number; height?: string;
  /** monospace for column-aligned documents; otherwise the text font, with widths measured */
  mono?: boolean;
  /** redraw the minimap when the highlight colours change */
  colorKey?: boolean;
  /** show the original on hovering a placeholder */
  peek?: boolean;
  onNever?: (value: string) => void; onAlways?: (value: string) => void;
}

/** Width of one character (monospace) or of each code point (proportional), measured in the viewer's own font. */
function useFontMetrics(mono: boolean): [React.RefObject<HTMLSpanElement | null>, number, (cp: number) => number, (s: string) => number] {
  const ref = useRef<HTMLSpanElement>(null);
  const [font, setFont] = useState({ w: 7.8, css: "", rep: "", n: 0 });
  useLayoutEffect(() => {
    const measure = () => {
      const el = ref.current;
      if (!el) return;
      const cs = getComputedStyle(el), cw = el.getBoundingClientRect().width / 40;
      const monoFamily = cs.getPropertyValue("--font-mono").trim() || "monospace";
      setFont((f) => ({ w: cw > 2 ? cw : f.w, css: `${cs.fontSize} ${cs.fontFamily}`, rep: `600 12px ${monoFamily}`, n: f.n + 1 }));
    };
    measure();
    document.fonts?.ready.then(measure).catch(() => {});
    document.fonts?.addEventListener("loadingdone", measure);   // web fonts may arrive after first paint
    return () => document.fonts?.removeEventListener("loadingdone", measure);
  }, [mono]);
  const [advance, repWidth] = useMemo(() => {
    const g = typeof document === "undefined" ? null : document.createElement("canvas").getContext("2d");
    const measureIn = (f: string, s: string) => { if (!g || !f) return s.length * 8; g.font = f; g.fontKerning = "none"; return g.measureText(s).width; };
    const cache = new Map<number, number>();
    const adv = (cp: number) => {
      let w = cache.get(cp);
      if (w === undefined) { w = cp === 9 ? 4 * measureIn(font.css, " ") : measureIn(font.css, String.fromCodePoint(cp)); cache.set(cp, w); }
      return w;
    };
    return [adv, (s: string) => measureIn(font.rep, s)];
  }, [font]);
  return [ref, font.w, advance, repWidth];
}

const Row = memo(function Row({ text, a, b, top, spans, i0, focus, hidden, dim, replacements, side }: {
  text: string; a: number; b: number; top: number; spans: ReviewSpan[]; i0: number; focus: number; hidden: Set<PiiType>; dim?: (s: ReviewSpan) => boolean;
  replacements?: string[]; side: "orig" | "out";
}) {
  const out: ReactNode[] = [];
  let pos = a;
  for (let i = i0; i < spans.length && spans[i].start < b; i++) {
    const s = spans[i];
    const from = Math.max(s.start, a), to = Math.min(s.end, b);
    if (to <= from) continue;
    if (from > pos) out.push(text.slice(pos, from));
    if (side === "out" && s.accepted) {
      // show the replacement once, where the finding starts
      if (s.start >= a) out.push(<span key={s.id} className="rep" data-id={s.id} data-peek={s.id}>{replacements?.[s.id] ?? "█"}</span>);
    } else {
      const first = s.start >= a;
      out.push(
        <mark key={s.id + (first ? "" : "c")} data-peek={s.id} id={first && side === "orig" ? `f-${s.id}` : undefined} data-id={s.id} className={`f ${typeClass(s.type)}`}
          data-off={s.accepted ? undefined : "1"} data-focus={s.id === focus ? "1" : undefined} data-dim={dim?.(s) ? "1" : undefined} data-plain={hidden.has(s.type) ? "1" : undefined}>
          {text.slice(from, to)}
        </mark>,
      );
    }
    pos = to;
  }
  if (pos < b) out.push(text.slice(pos, b));
  return <div className="doc-row" style={{ top }} data-a={a}>{out.length ? out : "​"}</div>;
});

export const Viewer = forwardRef<ViewerHandle, Props>(function Viewer(p, ref) {
  const { text, spans, focus, mode } = p;
  const scroller = useRef<HTMLDivElement>(null), canvas = useRef<HTMLCanvasElement>(null);
  const mono = !!p.mono;
  const [probe, charW, advance, repWidth] = useFontMetrics(mono);
  const [size, setSize] = useState({ w: 800, h: 480 });
  const [scrollTop, setScrollTop] = useState(0);
  const raf = useRef(0);

  useLayoutEffect(() => {
    const el = scroller.current!;
    const ro = new ResizeObserver(() => setSize({ w: el.clientWidth, h: el.clientHeight }));
    ro.observe(el); setSize({ w: el.clientWidth, h: el.clientHeight });
    return () => ro.disconnect();
  }, []);

  const paneW = mode === "diff" ? Math.floor(size.w / 2) : size.w;
  const room = paneW - PAD_X * 2 - 6;
  const cols = mono ? Math.max(20, Math.floor(room / charW)) : Math.max(120, Math.floor(room));
  // where the output is shown beside or instead of the original, leave room for replacements longer than their values
  const reps = mode === "review" ? undefined : p.replacements;
  const metrics = useMemo<Metrics | undefined>(() => {
    const extra = new Map<number, number>();
    if (reps) for (const s of spans) {
      const r = reps[s.id];
      if (!r) continue;
      let d = 0;
      if (mono) d = Math.max(0, r.length - (s.end - s.start));
      else { let w = 0; for (let i = s.start; i < s.end; i++) w += advance(text.charCodeAt(i)); d = Math.max(0, repWidth(r) - w); }
      if (d) extra.set(s.start, d);
    }
    if (mono) return extra.size ? { advance: () => 1, extra: (i) => extra.get(i) ?? 0 } : undefined;
    return { advance, extra: (i) => extra.get(i) ?? 0 };
  }, [mono, advance, repWidth, reps, spans, text]);
  const rows = useMemo(() => wrapRows(text, cols, metrics), [text, cols, metrics]);
  const total = rows.count * ROW_H;

  const onScroll = useCallback(() => {
    cancelAnimationFrame(raf.current);
    raf.current = requestAnimationFrame(() => { if (scroller.current) setScrollTop(scroller.current.scrollTop); });
  }, []);

  const scrollToSpan = useCallback((id: number) => {
    const s = spans[id], el = scroller.current;
    if (!s || !el) return;
    const y = rowAt(rows, s.start) * ROW_H;
    if (y < el.scrollTop + ROW_H || y > el.scrollTop + el.clientHeight - ROW_H * 9) el.scrollTop = Math.max(0, y - Math.min(el.clientHeight / 3, 160));
  }, [spans, rows]);

  useImperativeHandle(ref, () => ({
    scrollToSpan, focus: () => scroller.current?.focus(), rows: () => rows,
    selection: () => {
      const sel = window.getSelection(), el = scroller.current;
      if (!sel || sel.isCollapsed || !el || !el.contains(sel.anchorNode) || !el.contains(sel.focusNode)) return null;
      const off = (node: Node, o: number): number | null => {
        const row = (node.nodeType === 1 ? (node as Element) : node.parentElement)?.closest<HTMLElement>(".doc-row");
        if (!row || !row.closest("[data-side='orig']")) return null;
        const r = document.createRange(); r.selectNodeContents(row); r.setEnd(node, o);
        return Number(row.dataset.a) + r.toString().replace(/​/g, "").length;
      };
      const x = off(sel.anchorNode!, sel.anchorOffset), y = off(sel.focusNode!, sel.focusOffset);
      if (x === null || y === null || x === y) return null;
      return { start: Math.min(x, y), end: Math.max(x, y) };
    },
  }), [scrollToSpan, rows]);

  useEffect(() => { if (focus >= 0) scrollToSpan(focus); }, [focus, scrollToSpan]);

  // ---- visible window
  const first = Math.max(0, Math.floor(scrollTop / ROW_H) - OVERSCAN);
  const last = Math.min(rows.count, Math.ceil((scrollTop + size.h) / ROW_H) + OVERSCAN);
  const rendered: ReactNode[] = [];
  for (let r = first; r < last; r++) {
    const a = rows.start[r], b = rows.end[r], i0 = firstSpanAfter(spans, a), top = r * ROW_H;
    if (mode === "diff") {
      rendered.push(
        <div key={r} className="absolute left-0 right-0" style={{ top, height: ROW_H }}>
          <div className="absolute inset-y-0 left-0 overflow-hidden" style={{ width: "50%" }}><RowWrap side="orig"><Row text={text} a={a} b={b} top={0} spans={spans} i0={i0} focus={focus} hidden={p.hidden} dim={p.dim} side="orig" /></RowWrap></div>
          <div className="absolute inset-y-0 right-0 overflow-hidden" style={{ width: "50%", borderLeft: "1px solid var(--border)" }}><RowWrap side="out"><Row text={text} a={a} b={b} top={0} spans={spans} i0={i0} focus={-1} hidden={p.hidden} replacements={p.replacements} side="out" /></RowWrap></div>
        </div>,
      );
    } else if (mode === "output") rendered.push(<RowWrap key={r} side="out" top={top}><Row text={text} a={a} b={b} top={0} spans={spans} i0={i0} focus={-1} hidden={p.hidden} replacements={p.replacements} side="out" /></RowWrap>);
    else rendered.push(<RowWrap key={r} side="orig" top={top}><Row text={text} a={a} b={b} top={0} spans={spans} i0={i0} focus={focus} hidden={p.hidden} dim={p.dim} side="orig" /></RowWrap>);
  }

  // ---- popover for the focused finding
  const f = focus >= 0 ? spans[focus] : undefined;
  let pop: ReactNode = null;
  if (f) {
    const r = rowAt(rows, f.start);
    let x = 0;
    if (mono) x = (f.start - rows.start[r]) * charW;
    else for (let i = rows.start[r]; i < f.start; i++) x += advance(text.charCodeAt(i));
    const left = Math.max(8, Math.min(size.w - POP_W - 24, PAD_X + x - 12));
    const below = (r + 1) * ROW_H + 6;
    pop = <FindingPopover span={f} value={text.slice(f.start, f.end)} style={{ top: below, left, width: Math.min(POP_W, size.w - 16) }} same={p.sameValueCount(f.id)}
      onToggle={() => p.onToggle(f.id)} onToggleValue={() => p.onToggleValue(f.id)} onRetype={(t) => p.onRetype(f.id, t)} onRemove={() => p.onRemove(f.id)}
      onNever={p.onNever && (() => p.onNever!(text.slice(f.start, f.end)))} onAlways={p.onAlways && (() => p.onAlways!(text.slice(f.start, f.end)))} />;
  }

  // ---- minimap (scrollbar markers)
  useEffect(() => {
    const cv = canvas.current;
    if (!cv) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1), H = size.h, W = 14;
    cv.width = W * dpr; cv.height = H * dpr;
    const g = cv.getContext("2d")!;
    g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
    const css = getComputedStyle(cv), colour: Record<string, string> = {};
    for (const t of TYPES) colour[t] = css.getPropertyValue(`--t-${TYPE_INFO[t].token}-bd`).trim() || "#888";
    const off = css.getPropertyValue("--border-strong").trim() || "#999";
    const scale = rows.count * ROW_H <= H ? ROW_H : H / rows.count;
    let lastY = -1, lastType = "";
    for (const s of spans) {
      const y = Math.floor(rowAt(rows, s.start) * scale);
      const key = s.accepted ? s.type : "off";
      if (y === lastY && key === lastType) continue;      // at most one mark per pixel row and colour
      g.fillStyle = s.accepted ? colour[s.type] : off;
      g.fillRect(s.accepted ? 2 : 6, y, s.accepted ? 10 : 4, Math.max(2, Math.min(4, scale)));
      lastY = y; lastType = key;
    }
    if (total > H) {
      g.strokeStyle = css.getPropertyValue("--fg").trim() || "#000"; g.lineWidth = 1;
      g.strokeRect(0.5, Math.floor((scrollTop / total) * H) + 0.5, W - 1, Math.max(8, Math.floor((H / total) * H)));
    }
  }, [spans, rows, size.h, scrollTop, total, p.colorKey]);

  const mapJump = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const el = scroller.current!, rect = e.currentTarget.getBoundingClientRect();
    const frac = Math.max(0, Math.min(1, (e.clientY - rect.top) / rect.height));
    el.scrollTop = Math.max(0, (rows.count * ROW_H <= size.h ? frac * size.h : frac * total) - size.h / 2);
  };

  const { handlers: peekOn, node: peekNode } = usePeek((k, el) => {
    const s = spans[Number(k)];
    if (!s) return null;
    if (el.classList.contains("rep")) return { title: "Original", value: text.slice(s.start, s.end) };
    const rep = s.accepted ? p.replacements?.[s.id] : "";
    return { title: s.accepted ? "Will be replaced with" : "Stays visible", value: s.accepted ? rep || TYPE_INFO[s.type].short : text.slice(s.start, s.end) };
  }, !!p.peek && focus < 0);

  const onClick = (e: React.MouseEvent) => {
    const rep = (e.target as HTMLElement).closest<HTMLElement>(".rep[data-id]");
    if (rep) return p.onFocus(Number(rep.dataset.id));       // a placeholder opens the card; it never toggles
    const m = (e.target as HTMLElement).closest<HTMLElement>("mark[data-id]");
    if (!m || (window.getSelection() && !window.getSelection()!.isCollapsed)) return;
    const id = Number(m.dataset.id);
    if (id === focus) p.onToggle(id); else p.onFocus(id);
  };

  return (
    // fits short documents; while the detail card is open there is room below the last line for it
    <div className="relative flex" style={{ height: p.height ?? `min(62vh, 640px, ${Math.max(120, total + (pop ? 270 : 18))}px)` }}>
      <span aria-hidden="true" className="pointer-events-none invisible absolute left-0 top-0 h-0 w-0 overflow-hidden"><span ref={probe} className={`doc ${mono ? "doc-mono" : ""} absolute whitespace-nowrap`}>{"0".repeat(40)}</span></span>
      <div ref={scroller} onClick={onClick} {...peekOn} onScroll={() => { onScroll(); peekOn.onScroll(); }} tabIndex={0} role="group" data-testid="viewer"
        aria-label={`Document with ${spans.length} findings. Press j or k to move between findings, x to redact or keep, question mark for all shortcuts.`}
        aria-activedescendant={f ? `f-${f.id}` : undefined}
        className={`doc ${mono ? "doc-mono" : ""} relative min-w-0 flex-1 overflow-y-auto overflow-x-hidden rounded-l-lg`} style={{ background: mode === "diff" ? "linear-gradient(90deg, var(--surface) 50%, var(--surface-2) 50%)" : "var(--surface)", border: "1px solid var(--border)", overscrollBehavior: "contain" }}>
        <div style={{ height: total + (pop ? 260 : 0), position: "relative" }}>
          {rendered}
          {pop}
        </div>
      </div>
      {peekNode}
      <canvas ref={canvas} onPointerDown={mapJump} onPointerMove={(e) => e.buttons === 1 && mapJump(e)} aria-hidden="true" data-testid="minimap"
        className="flex-none cursor-pointer rounded-r-lg" style={{ width: 14, height: "100%", background: "var(--surface-2)", border: "1px solid var(--border)", borderLeft: 0, touchAction: "none" }} />
    </div>
  );
});

function RowWrap({ children, side, top }: { children: ReactNode; side: "orig" | "out"; top?: number }) {
  // data-side marks original-text rows so text selection can be mapped back to document offsets
  return <div data-side={side} style={top === undefined ? undefined : { position: "absolute", left: 0, right: 0, top, height: ROW_H }} className="doc-rowwrap">{children}</div>;
}

function FindingPopover({ span: s, value, style, same, onToggle, onToggleValue, onRetype, onRemove, onNever, onAlways }: {
  span: ReviewSpan; value: string; style: CSSProperties; same: number; onToggle: () => void; onToggleValue: () => void; onRetype: (t: PiiType) => void; onRemove: () => void; onNever?: () => void; onAlways?: () => void;
}) {
  const info = TYPE_INFO[s.type];
  const conf = s.score === null || s.score === undefined ? null : Math.round(s.score * 100);
  const sources = (s.sources?.length ? s.sources : [s.source]).filter((x, i, a) => a.indexOf(x) === i);
  return (
    <div role="status" aria-live="polite" data-testid="popover" className="card absolute z-10 p-3 text-[13px] leading-5" style={{ ...style, fontFamily: "var(--font-sans)", boxShadow: "var(--shadow)", whiteSpace: "normal" }}
      onClick={(e) => e.stopPropagation()}>
      <div className="flex items-center gap-2">
        <span className={`chip ${typeClass(s.type)}`}>{info.short}</span>
        <span className="font-semibold">{s.accepted ? "Will be redacted" : "Kept as is"}</span>
        <span className="ml-auto muted">{conf === null ? "pattern match" : `${conf}% confidence`}</span>
      </div>
      <div className="mono mt-2 max-h-10 overflow-hidden break-all rounded px-1.5 py-0.5 text-xs" style={{ background: "var(--surface-2)" }}>{value.length > 90 ? value.slice(0, 90) + "…" : value}</div>
      <dl className="mt-2 space-y-1">
        <div className="flex gap-2"><dt className="w-14 flex-none muted">Found by</dt><dd>{sources.map((x) => SOURCE_NAMES[x] ?? x).join(", ")}</dd></div>
        {!!s.why?.length && <div className="flex gap-2"><dt className="w-14 flex-none muted">Why</dt><dd><ul>{s.why.slice(0, 4).map((w) => <li key={w}>{w}</li>)}</ul></dd></div>}
      </dl>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        <button type="button" className="btn btn-sm btn-primary" onClick={onToggle}>{s.accepted ? "Keep" : "Redact"} <span className="kbd">x</span></button>
        {same > 1 && <button type="button" className="btn btn-sm" onClick={onToggleValue}>{s.accepted ? "Keep" : "Redact"} all {same}</button>}
        <label className="sr-only" htmlFor="pop-type">Category</label>
        <select id="pop-type" className="input ml-auto w-auto py-0 text-xs" style={{ minHeight: "1.75rem" }} value={s.type} onChange={(e) => onRetype(e.target.value as PiiType)}>
          {TYPES.map((t) => <option key={t} value={t}>{TYPE_INFO[t].short}</option>)}
        </select>
        {(s.source === "manual" || s.source === "custom") && <button type="button" className="btn btn-sm" onClick={onRemove}>Remove</button>}
      </div>
      {(onNever || onAlways) && (
        <div className="mt-2 flex flex-wrap gap-2 border-t pt-2" style={{ borderColor: "var(--border)" }}>
          {onNever && <button type="button" className="btn btn-ghost btn-sm" onClick={onNever}>Never redact this</button>}
          {onAlways && s.source !== "custom" && <button type="button" className="btn btn-ghost btn-sm" onClick={onAlways}>Always redact this</button>}
        </div>
      )}
    </div>
  );
}
