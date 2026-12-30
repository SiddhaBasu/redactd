"use client";
// Hover (or keyboard-focus) a placeholder to see what it hides, or a highlight to see what it becomes.
import { useState, type ReactNode, type SyntheticEvent } from "react";

interface Tip { x: number; y: number; title: string; value: string }

/** Spread `handlers` on a container; elements inside it with data-peek="<key>" get a tooltip from `lookup`. */
export function usePeek(lookup: (key: string, el: HTMLElement) => { title: string; value: string } | null, on = true) {
  const [tip, setTip] = useState<Tip | null>(null);
  const show = (e: SyntheticEvent) => {
    const el = (e.target as HTMLElement).closest<HTMLElement>("[data-peek]");
    const found = on && el ? lookup(el.dataset.peek!, el) : null;
    if (!el || !found) return setTip(null);
    const r = el.getBoundingClientRect();
    setTip({ x: Math.max(8, Math.min(r.left, window.innerWidth - 328)), y: r.top > 90 ? r.top - 6 : r.bottom + 6, ...found });
  };
  const hide = () => setTip(null);
  const node: ReactNode = tip && (
    <div role="tooltip" data-testid="peek" className="card pointer-events-none fixed z-50 max-w-80 px-2.5 py-1.5 text-xs" style={{ left: tip.x, top: tip.y, transform: tip.y < 90 ? undefined : "translateY(-100%)", boxShadow: "var(--shadow)" }}>
      <div className="muted">{tip.title}</div>
      <div className="mono break-all">{tip.value.length > 160 ? tip.value.slice(0, 160) + "…" : tip.value}</div>
    </div>
  );
  return { handlers: { onMouseOver: show, onMouseLeave: hide, onFocus: show, onBlur: hide, onScroll: hide }, node };
}

/** A redacted output whose placeholders can be hovered to show the original. `marks` and `originals` are parallel. */
export function PeekText({ output, marks, originals, on = true, limit = 20_000, className, label, testId }: {
  output: string; marks: [number, number][]; originals: string[]; on?: boolean; limit?: number; className?: string; label: string; testId?: string;
}) {
  const { handlers, node } = usePeek((k) => ({ title: "Original", value: originals[Number(k)] }), on);
  const parts: ReactNode[] = [];
  let at = 0;
  for (let i = 0; i < marks.length && marks[i][0] < limit; i++) {
    const [a, b] = marks[i];
    parts.push(output.slice(at, a), <span key={i} className="rep" data-peek={i} tabIndex={on ? 0 : undefined}>{output.slice(a, b)}</span>);
    at = b;
  }
  parts.push(output.slice(at, Math.max(at, limit)));
  return (
    <>
      <pre className={className} tabIndex={0} aria-label={label} data-testid={testId} {...handlers}>{parts}{output.length > limit ? "\n… (preview shortened; the download is complete)" : ""}</pre>
      {node}
    </>
  );
}
