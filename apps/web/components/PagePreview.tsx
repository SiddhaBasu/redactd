"use client";
// The pages as they will be exported. Click a box to show or hide what is under it; drag to draw a new one (over a
// signature, a face, a logo, anything the detectors cannot see). Boxes drawn by hand are removed with a click.
import { useEffect, useRef, useState } from "react";
import { openPages, type Box, type PdfDoc } from "../lib/pdf";
import { usePeek } from "./Peek";

const SHOWN = 20;

export function PagePreview({ doc, boxes, manual, onToggle, onDraw, onErase, original, peek }: {
  doc: PdfDoc; /** findings; `off` ones stay visible and are drawn as outlines */ boxes: (Box & { off?: boolean })[]; manual: Box[];
  onToggle: (span: number) => void; onDraw: (b: Box) => void; onErase: (b: Box) => void; original: (span: number) => string; peek: boolean;
}) {
  const canvases = useRef<(HTMLCanvasElement | null)[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [drag, setDrag] = useState<{ page: number; x0: number; y0: number; x1: number; y1: number } | null>(null);
  const pages = Math.min(doc.pages, SHOWN);
  const { handlers, node } = usePeek((k) => ({ title: "Under this box", value: original(Number(k)) }), peek);

  useEffect(() => {
    let stop = false;
    (async () => {
      const source = await openPages(doc);
      try {
        for (let n = 0; n < pages && !stop; n++) {
          const c = canvases.current[n];
          if (c) await source.render(n, c, Math.min(2, 1400 / doc.views[n].width));
        }
      } finally { await source.close(); }
    })().catch(() => setError("The pages could not be drawn."));
    return () => { stop = true; };
  }, [doc, pages]);

  const at = (e: React.PointerEvent, page: number) => {
    const r = e.currentTarget.getBoundingClientRect(), v = doc.views[page];
    return { x: ((e.clientX - r.left) / r.width) * v.width, y: ((e.clientY - r.top) / r.height) * v.height };
  };
  const finish = () => {
    if (drag) {
      const [x0, x1] = [drag.x0, drag.x1].sort((a, b) => a - b), [y0, y1] = [drag.y0, drag.y1].sort((a, b) => a - b);
      if (x1 - x0 > 4 && y1 - y0 > 4) onDraw({ page: drag.page, quad: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]], label: "" });
    }
    setDrag(null);
  };

  return (
    <div className="ws-pages space-y-4" data-testid="pages" {...handlers}>
      <p className="text-xs muted">Click a box to show or hide what is under it. Drag on the page to cover anything else, such as a signature or a photo.</p>
      {error && <p className="alert alert-danger" role="alert">{error}</p>}
      {Array.from({ length: pages }, (_, n) => {
        const v = doc.views[n];
        const pct = (q: Box["quad"]) => {
          const xs = q.map((p) => p[0]), ys = q.map((p) => p[1]), x = Math.min(...xs), y = Math.min(...ys);
          return { left: `${(100 * x) / v.width}%`, top: `${(100 * y) / v.height}%`, width: `${(100 * (Math.max(...xs) - x)) / v.width}%`, height: `${(100 * (Math.max(...ys) - y)) / v.height}%` };
        };
        return (
          <figure key={n} className="mx-auto max-w-3xl">
            <div className="relative select-none" style={{ touchAction: "none", cursor: "crosshair" }} data-testid={`page-${n + 1}`}
              onPointerDown={(e) => { if ((e.target as HTMLElement).tagName === "BUTTON") return; const p = at(e, n); e.currentTarget.setPointerCapture(e.pointerId); setDrag({ page: n, x0: p.x, y0: p.y, x1: p.x, y1: p.y }); }}
              onPointerMove={(e) => { if (drag?.page === n) { const p = at(e, n); setDrag({ ...drag, x1: p.x, y1: p.y }); } }} onPointerUp={finish}>
              <canvas ref={(c) => { canvases.current[n] = c; }} className="block w-full rounded border" style={{ borderColor: "var(--border)", aspectRatio: `${v.width} / ${v.height}` }} />
              {boxes.filter((b) => b.page === n).map((b, i) => (
                <button key={i} type="button" className="pbox" data-off={b.off ? "1" : undefined} data-peek={b.span} style={pct(b.quad)}
                  aria-label={`${b.off ? "Hide" : "Show"} ${original(b.span!)}`} onClick={() => onToggle(b.span!)} />
              ))}
              {manual.filter((b) => b.page === n).map((b, i) => (
                <button key={`m${i}`} type="button" className="pbox" data-manual="1" style={pct(b.quad)} aria-label="Remove this box" title="Remove this box" onClick={() => onErase(b)} />
              ))}
              {drag?.page === n && <span className="pbox" data-manual="1" style={pct([[drag.x0, drag.y0], [drag.x1, drag.y1]])} />}
            </div>
            <figcaption className="mt-1 text-center text-xs muted">Page {n + 1} of {doc.pages}</figcaption>
          </figure>
        );
      })}
      {doc.pages > SHOWN && <p className="text-center text-xs muted">The first {SHOWN} pages are previewed. All {doc.pages} are redacted in the download.</p>}
      {node}
    </div>
  );
}
