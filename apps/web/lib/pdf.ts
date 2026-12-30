// PDF in, redacted PDF out, entirely in the browser.
//
// Reading: pdf.js gives the text of each page in runs with a position. We join the runs into one string (what the
// detectors see) and remember where each run landed in it, so a finding can be traced back to the page.
//
// Writing: each page is drawn to a picture, the findings are painted over, and a new PDF is built from the pictures.
// Nothing from the original file is copied, so text under a black box, comments, form values, attachments and
// metadata cannot survive. The price: the new PDF cannot be searched.

export const MAX_PDF_BYTES = 10_000_000, MAX_PDF_PAGES = 100;

export interface Run { start: number; end: number; page: number; str: string; transform: number[]; width: number; font: string }
/** Glyph widths per font, in 1/1000 em, taken from the page's drawing instructions. */
export type Widths = Map<string, Map<string, number>>;
/** A page as shown: size at scale 1, and (for PDF) the transform from PDF space to it. */
export interface View { width: number; height: number; transform: number[] }
export type Quad = [number, number][];
export interface PdfDoc {
  /** pdf: text read from the file. scan / image: text read from the picture by OCR (lib/ocr.ts). */
  kind: "pdf" | "scan" | "image";
  data: Uint8Array; text: string; runs: Run[]; widths: Widths; pages: number; imagePages: number[]; views: View[];
  /** OCR only: the box of each run (parallel to runs), and words read with too little confidence */
  quads?: Quad[]; unclear?: Box[];
}
export interface TextItem { str: string; transform: number[]; width: number; fontName: string; hasEOL?: boolean }
/** Four corners on a page. `span` is the finding it hides, when there is one. */
export interface Box { page: number; quad: Quad; label: string; span?: number }
export interface Target { start: number; end: number; label: string; id?: number }

const size = (t: number[]) => Math.hypot(t[2], t[3]) || Math.hypot(t[0], t[1]) || 1;

/** Joins the runs of all pages into the text that is scanned. */
export function buildText(pages: TextItem[][]): { text: string; runs: Run[] } {
  let text = ""; const runs: Run[] = [];
  pages.forEach((items, page) => {
    if (page) text += "\n\n";
    let prev: TextItem | null = null;
    for (const it of items) {
      if (prev && it.str && !text.endsWith("\n") && !/\s$/.test(text) && !/^\s/.test(it.str)) {
        const s = size(prev.transform), len = Math.hypot(prev.transform[0], prev.transform[1]) || 1;
        const ux = prev.transform[0] / len, uy = prev.transform[1] / len;
        const dx = it.transform[4] - prev.transform[4], dy = it.transform[5] - prev.transform[5];
        const gap = dx * ux + dy * uy - prev.width, off = Math.abs(dy * ux - dx * uy);
        if (off > s * 0.5) text += "\n"; else if (gap > s * 0.15) text += " ";
      }
      if (it.str) {
        runs.push({ start: text.length, end: text.length + it.str.length, page, str: it.str, transform: it.transform, width: it.width, font: it.fontName });
        text += it.str; prev = it;
      }
      if (it.hasEOL) { text += "\n"; prev = null; }
    }
  });
  return { text, runs };
}

/** Where each character of a run starts, as a distance along the run; the last entry is the run's width. */
export function offsets(run: Run, widths: Widths): number[] {
  const font = widths.get(run.font), chars = [...Array(run.str.length).keys()].map((i) => run.str[i]);
  const known = font ? [...font.values()] : [];
  const average = known.length ? known.reduce((a, b) => a + b, 0) / known.length : 550;
  const w = chars.map((c) => font?.get(c) ?? (c === " " ? 280 : average));
  const natural = w.reduce((a, b) => a + b, 0) || 1;
  // justified lines stretch the spaces; otherwise any difference is spread evenly
  const em = size(run.transform) / 1000, spaces = chars.filter((c) => c === " ").length;
  const extra = run.width - natural * em;
  const scaled = extra > 0 && spaces ? w.map((x, i) => x * em + (chars[i] === " " ? extra / spaces : 0)) : w.map((x) => (x / natural) * run.width);
  const out = [0];
  for (const x of scaled) out.push(out[out.length - 1] + x);
  return out;
}

/** The boxes that hide `spans`. Each is padded, so that it covers more rather than less. */
export function boxesFor(doc: Pick<PdfDoc, "runs" | "widths">, spans: Target[]): Box[] {
  const sorted = [...spans].sort((a, b) => a.start - b.start), boxes: Box[] = [];
  for (const span of sorted) {
    let labelled = false;
    // runs are in text order: find the first that ends after the span starts
    let lo = 0, hi = doc.runs.length;
    while (lo < hi) { const m = (lo + hi) >> 1; if (doc.runs[m].end <= span.start) lo = m + 1; else hi = m; }
    for (let i = lo; i < doc.runs.length && doc.runs[i].start < span.end; i++) {
      const run = doc.runs[i], from = Math.max(0, span.start - run.start), to = Math.min(run.str.length, span.end - run.start);
      if (to <= from || !run.str.slice(from, to).trim()) continue;
      const at = offsets(run, doc.widths), [a, b, c, d, e, f] = run.transform, s = size(run.transform);
      const len = Math.hypot(a, b) || 1, ux = a / len, uy = b / len, vl = Math.hypot(c, d) || 1, vx = c / vl, vy = d / vl;
      const x0 = at[from] - s * 0.15, x1 = at[to] + s * 0.15, y0 = -s * 0.3, y1 = s * 1.0;
      const p = (x: number, y: number): [number, number] => [e + ux * x + vx * y, f + uy * x + vy * y];
      boxes.push({ page: run.page, quad: [p(x0, y0), p(x1, y0), p(x1, y1), p(x0, y1)], label: labelled ? "" : span.label, span: span.id });
      labelled = true;
    }
  }
  return boxes;
}

/** The boxes that hide `spans`, in page-view coordinates (origin top left), whatever the kind of document. */
export function viewBoxes(doc: PdfDoc, spans: Target[]): Box[] {
  if (doc.kind === "pdf") return boxesFor(doc, spans).map((b) => ({ ...b, quad: b.quad.map(([x, y]): [number, number] => {
    const [a, c2, c, d, e, f] = doc.views[b.page].transform;
    return [a * x + c * y + e, c2 * x + d * y + f];
  }) }));
  // read by OCR: cover each word the finding touches, whole, with a margin
  const boxes: Box[] = [];
  for (const span of spans) {
    let labelled = false;
    let lo = 0, hi = doc.runs.length;
    while (lo < hi) { const m = (lo + hi) >> 1; if (doc.runs[m].end <= span.start) lo = m + 1; else hi = m; }
    for (let i = lo; i < doc.runs.length && doc.runs[i].start < span.end; i++) {
      boxes.push({ page: doc.runs[i].page, quad: pad(doc.quads![i]), label: labelled ? "" : span.label, span: span.id });
      labelled = true;
    }
  }
  return boxes;
}
/** Grows an upright box by a fifth of its height on every side. */
export function pad(q: Quad): Quad {
  const m = (q[3][1] - q[0][1]) * 0.2;
  return [[q[0][0] - m, q[0][1] - m], [q[1][0] + m, q[1][1] - m], [q[2][0] + m, q[2][1] + m], [q[3][0] - m, q[3][1] + m]];
}

/** A minimal PDF holding one JPEG per page. `width` and `height` are in points. */
export function imagePdf(pages: { jpeg: Uint8Array; width: number; height: number; px: number; py: number }[]): Uint8Array {
  const enc = new TextEncoder(), parts: Uint8Array[] = [], at: number[] = [];
  let length = 0;
  const put = (x: string | Uint8Array) => { const b = typeof x === "string" ? enc.encode(x) : x; parts.push(b); length += b.length; };
  const obj = (n: number, dict: string, stream?: Uint8Array) => {
    at[n] = length; put(`${n} 0 obj\n${dict}\n`);
    if (stream) { put("stream\n"); put(stream); put("\nendstream\n"); }
    put("endobj\n");
  };
  put("%PDF-1.4\n%\u00e2\u00e3\u00cf\u00d3\n");
  obj(1, "<</Type/Catalog/Pages 2 0 R>>");
  obj(2, `<</Type/Pages/Count ${pages.length}/Kids[${pages.map((_, i) => `${3 + i * 3} 0 R`).join(" ")}]>>`);
  pages.forEach((p, i) => {
    const n = 3 + i * 3, w = +p.width.toFixed(2), h = +p.height.toFixed(2), draw = enc.encode(`q ${w} 0 0 ${h} 0 0 cm /I Do Q`);
    obj(n, `<</Type/Page/Parent 2 0 R/MediaBox[0 0 ${w} ${h}]/Resources<</XObject<</I ${n + 2} 0 R>>>>/Contents ${n + 1} 0 R>>`);
    obj(n + 1, `<</Length ${draw.length}>>`, draw);
    obj(n + 2, `<</Type/XObject/Subtype/Image/Width ${p.px}/Height ${p.py}/ColorSpace/DeviceRGB/BitsPerComponent 8/Filter/DCTDecode/Length ${p.jpeg.length}>>`, p.jpeg);
  });
  const xref = length, count = 3 + pages.length * 3;
  put(`xref\n0 ${count}\n0000000000 65535 f \n${at.slice(1).map((o) => `${String(o).padStart(10, "0")} 00000 n \n`).join("")}`);
  put(`trailer\n<</Size ${count}/Root 1 0 R>>\nstartxref\n${xref}\n%%EOF\n`);
  const out = new Uint8Array(length); let k = 0;
  for (const p of parts) { out.set(p, k); k += p.length; }
  return out;
}

// ---------------------------------------------------------------- browser only

async function pdfjs() {
  const lib = await import("pdfjs-dist/legacy/build/pdf.mjs");
  lib.GlobalWorkerOptions.workerSrc ||= new URL("pdfjs-dist/legacy/build/pdf.worker.min.mjs", import.meta.url).toString();
  return lib;
}
const open = (lib: Awaited<ReturnType<typeof pdfjs>>, data: Uint8Array) => lib.getDocument({
  data: data.slice(),            // pdf.js takes ownership of the buffer it is given
  cMapUrl: "/pdfjs/cmaps/", cMapPacked: true, standardFontDataUrl: "/pdfjs/standard_fonts/", wasmUrl: "/pdfjs/wasm/",
});

/** A PDF with no text at all comes back with `text` empty: the caller reads it with OCR (lib/ocr.ts). */
export async function readPdf(data: Uint8Array): Promise<PdfDoc> {
  if (data.length > MAX_PDF_BYTES) throw new Error("This PDF is larger than 10 MB.");
  const lib = await pdfjs(), task = open(lib, data);
  try {
    const pdf = await task.promise.catch((e: Error) => { throw new Error(e.name === "PasswordException" ? "Password-protected PDFs are not supported." : "This PDF could not be read."); });
    if (pdf.numPages > MAX_PDF_PAGES) throw new Error(`This PDF has ${pdf.numPages} pages; the limit is ${MAX_PDF_PAGES}.`);
    const items: TextItem[][] = [], widths: Widths = new Map(), imagePages: number[] = [], views: View[] = [];
    const images = new Set([lib.OPS.paintImageXObject, lib.OPS.paintInlineImageXObject, lib.OPS.paintImageMaskXObject, lib.OPS.paintImageXObjectRepeat]);
    for (let n = 1; n <= pdf.numPages; n++) {
      const page = await pdf.getPage(n), view = page.getViewport({ scale: 1 });
      views.push({ width: view.width, height: view.height, transform: [...view.transform] });
      items.push((await page.getTextContent()).items.filter((i): i is Extract<typeof i, { str: string }> => "str" in i));
      const ops = await page.getOperatorList({ annotationMode: lib.AnnotationMode.DISABLE });
      let font: Map<string, number> | undefined;
      ops.fnArray.forEach((fn, i) => {
        const args = ops.argsArray[i];
        if (images.has(fn) && imagePages[imagePages.length - 1] !== n) imagePages.push(n);
        else if (fn === lib.OPS.setFont) { font = widths.get(args[0]); if (!font) widths.set(args[0], (font = new Map())); }
        else if (fn === lib.OPS.showText && font) for (const g of args[0]) if (g && typeof g === "object" && g.unicode) font.set(g.unicode, g.width);
      });
      page.cleanup();
    }
    const { text, runs } = buildText(items);
    return { kind: "pdf", data, text: text.trim() ? text : "", runs, widths, pages: pdf.numPages, imagePages, views };
  } finally { await task.destroy(); }
}

const SCALE = 2, MAX_PIXELS = 12_000_000;     // 144 dpi for a PDF page; very large pages are drawn smaller
const exportScale = (doc: PdfDoc, v: View) => (doc.kind === "image" ? 1 : Math.min(doc.kind === "scan" ? 2.8 : SCALE, Math.sqrt(MAX_PIXELS / (v.width * v.height))));

/** Draws pages of a document. Call close() when done. */
export async function openPages(doc: PdfDoc): Promise<{ render: (n: number, canvas: HTMLCanvasElement, scale: number) => Promise<void>; close: () => Promise<void> }> {
  const fit = (canvas: HTMLCanvasElement, v: View, scale: number) => {
    canvas.width = Math.ceil(v.width * scale); canvas.height = Math.ceil(v.height * scale);
    const g = canvas.getContext("2d", { willReadFrequently: false })!;
    g.fillStyle = "#fff"; g.fillRect(0, 0, canvas.width, canvas.height);
    return g;
  };
  if (doc.kind === "image") {
    const bitmap = await createImageBitmap(new Blob([doc.data as Uint8Array<ArrayBuffer>]));      // applies the camera's rotation
    return {
      render: async (_n, canvas, scale) => { fit(canvas, doc.views[0], scale).drawImage(bitmap, 0, 0, canvas.width, canvas.height); },
      close: async () => bitmap.close(),
    };
  }
  const lib = await pdfjs(), task = open(lib, doc.data), pdf = await task.promise;
  return {
    render: async (n, canvas, scale) => {
      const page = await pdf.getPage(n + 1), viewport = page.getViewport({ scale });
      const g = fit(canvas, doc.views[n], scale);
      await page.render({ canvas, canvasContext: g, viewport, annotationMode: lib.AnnotationMode.DISABLE }).promise;
      g.setTransform(1, 0, 0, 1, 0, 0); page.cleanup();
    },
    close: () => task.destroy(),
  };
}

export function paint(g: CanvasRenderingContext2D, boxes: Box[], scale: number) {
  for (const box of boxes) {
    const q = box.quad.map(([x, y]) => [x * scale, y * scale]);
    g.beginPath(); q.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.closePath();
    g.fillStyle = "#000"; g.fill();
    if (!box.label) continue;
    const w = Math.hypot(q[1][0] - q[0][0], q[1][1] - q[0][1]), h = Math.hypot(q[3][0] - q[0][0], q[3][1] - q[0][1]);
    g.save(); g.translate(q[3][0], q[3][1]); g.rotate(Math.atan2(q[1][1] - q[0][1], q[1][0] - q[0][0]));
    g.font = `${Math.floor(h * 0.6)}px monospace`; g.fillStyle = "#fff"; g.textBaseline = "middle";
    if (g.measureText(box.label).width <= w - 4) g.fillText(box.label, 2, -h / 2);
    g.restore();
  }
}

export interface Redacted { bytes: Uint8Array; type: string; ext: "pdf" | "png" }
/** The redacted copy, built from pictures of the pages with the boxes painted in. `check` sees each painted page. */
export async function redactPages(doc: PdfDoc, spans: Target[], extra: Box[] = [], onPage?: (n: number, of: number) => void,
  check?: (canvas: HTMLCanvasElement, n: number) => Promise<void>): Promise<Redacted> {
  const boxes = [...viewBoxes(doc, spans), ...extra], source = await openPages(doc), out: Parameters<typeof imagePdf>[0] = [];
  try {
    for (let n = 0; n < doc.pages; n++) {
      onPage?.(n + 1, doc.pages);
      const view = doc.views[n], scale = exportScale(doc, view), canvas = document.createElement("canvas");
      await source.render(n, canvas, scale);
      paint(canvas.getContext("2d")!, boxes.filter((b) => b.page === n), scale);
      await check?.(canvas, n);
      const blob = await new Promise<Blob>((ok, fail) => canvas.toBlob((b) => (b ? ok(b) : fail(new Error("Could not draw this page."))), doc.kind === "image" ? "image/png" : "image/jpeg", 0.9));
      const bytes = new Uint8Array(await blob.arrayBuffer());
      if (doc.kind === "image") return { bytes, type: "image/png", ext: "png" };
      out.push({ jpeg: bytes, width: view.width, height: view.height, px: canvas.width, py: canvas.height });
      canvas.width = canvas.height = 0;
    }
    return { bytes: imagePdf(out), type: "application/pdf", ext: "pdf" };
  } finally { await source.close(); }
}

export const redactPdf = async (doc: PdfDoc, spans: Target[]) => (await redactPages(doc, spans)).bytes;
