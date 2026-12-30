// Reading pictures: screenshots, photos of pages and scanned PDFs, in the browser with tesseract.js (self-hosted).
// Good on screenshots and clean scans; poor on tilted or dim phone photos, which are refused rather than half read
// (docs/IMAGE_REDACTION.md). Beta: a person must check the page.
import { openPages, pad, type Box, type PdfDoc, type Quad, type Run } from "./pdf.ts";

export const MAX_IMAGE_BYTES = 10_000_000, MAX_SIDE = 3000, MAX_OCR_PAGES = 20;
const READ_SIDE = 3500;      // tesseract reads small letters badly: pictures are read enlarged (bench/ocr_cover.py)
const REFUSE_BELOW = 55, UNCLEAR_BELOW = 60;      // tesseract's own confidence, 0-100

export interface Word { text: string; confidence: number; x0: number; y0: number; x1: number; y1: number; line: number; block: number }

/** Words of all pages -> the text that is scanned, with each word's box. */
export function wordsToText(pages: Word[][]): { text: string; runs: Run[]; quads: Quad[]; unclear: Box[] } {
  let text = ""; const runs: Run[] = [], quads: Quad[] = [], unclear: Box[] = [];
  pages.forEach((words, page) => {
    if (page) text += "\n\n";
    let prev: Word | null = null;
    for (const w of words) {
      if (prev) text += w.block !== prev.block ? "\n\n" : w.line !== prev.line ? "\n" : " ";
      const quad: Quad = [[w.x0, w.y0], [w.x1, w.y0], [w.x1, w.y1], [w.x0, w.y1]];
      runs.push({ start: text.length, end: text.length + w.text.length, page, str: w.text, transform: [], width: w.x1 - w.x0, font: "" });
      quads.push(quad);
      if (w.confidence < UNCLEAR_BELOW) unclear.push({ page, quad: pad(quad), label: "" });
      text += w.text; prev = w;
    }
  });
  return { text, runs, quads, unclear };
}

type Worker = Awaited<ReturnType<(typeof import("tesseract.js"))["createWorker"]>>;
let worker: Promise<Worker> | null = null;
function ocr(): Promise<Worker> {
  worker ??= import("tesseract.js").then((t) => t.createWorker("eng", 1, {
    workerPath: "/tesseract/worker.min.js", corePath: "/tesseract", langPath: "/tesseract", workerBlobURL: false,
  }));
  worker.catch(() => { worker = null; });
  return worker;
}

export async function readWords(image: HTMLCanvasElement): Promise<{ words: Word[]; confidence: number }> {
  const { data } = await (await ocr()).recognize(image, {}, { blocks: true });
  const words: Word[] = []; let line = 0;
  (data.blocks ?? []).forEach((block, b) => block.paragraphs.forEach((p) => p.lines.forEach((l) => {
    for (const w of l.words) if (w.text.trim()) words.push({ text: w.text, confidence: w.confidence, ...w.bbox, line, block: b });
    line++;
  })));
  return { words, confidence: data.confidence };
}

/** Reads a scanned PDF (from readPdf, with no text) or a picture file. */
export async function readPictures(source: Uint8Array | PdfDoc, onPage?: (n: number, of: number) => void): Promise<PdfDoc> {
  let base: PdfDoc;
  if (source instanceof Uint8Array) {
    if (source.length > MAX_IMAGE_BYTES) throw new Error("This picture is larger than 10 MB.");
    const bitmap = await createImageBitmap(new Blob([source as Uint8Array<ArrayBuffer>])).catch(() => { throw new Error("This picture could not be read."); });
    const k = Math.min(1, MAX_SIDE / Math.max(bitmap.width, bitmap.height));
    base = { kind: "image", data: source, text: "", runs: [], widths: new Map(), pages: 1, imagePages: [],
      views: [{ width: Math.round(bitmap.width * k), height: Math.round(bitmap.height * k), transform: [1, 0, 0, 1, 0, 0] }] };
    bitmap.close();
  } else {
    if (source.pages > MAX_OCR_PAGES) throw new Error(`This scan has ${source.pages} pages; the limit for scans is ${MAX_OCR_PAGES}.`);
    base = { ...source, kind: "scan" };
  }
  const pages: Word[][] = [], renderer = await openPages(base);
  try {
    for (let n = 0; n < base.pages; n++) {
      onPage?.(n + 1, base.pages);
      const view = base.views[n], side = Math.max(view.width, view.height);
      const scale = base.kind === "image" ? Math.min(2, Math.max(1, READ_SIDE / side)) : Math.min(3.5, READ_SIDE / side);
      const canvas = document.createElement("canvas");
      await renderer.render(n, canvas, scale);
      const read = await readWords(canvas);
      if (read.words.length && read.confidence < REFUSE_BELOW) throw new Error("This picture is too hard to read reliably. Retake it straight, sharp and well lit, or use a scan.");
      pages.push(read.words.map((w) => ({ ...w, x0: w.x0 / scale, x1: w.x1 / scale, y0: w.y0 / scale, y1: w.y1 / scale })));
    }
  } finally { await renderer.close(); }
  const out = wordsToText(pages);
  if (!out.text.trim()) throw new Error("No text was found in this picture. Retake it straight, sharp and well lit.");
  return { ...base, ...out };
}

const squash = (s: string) => s.toLowerCase().replace(/[^\p{L}\p{N}]/gu, "");
/** Reads a painted page again and reports which hidden values can still be read on it. */
export async function stillReadable(canvas: HTMLCanvasElement, values: string[]): Promise<string[]> {
  const text = squash((await readWords(canvas)).words.map((w) => w.text).join(""));
  return values.filter((v) => squash(v).length >= 5 && text.includes(squash(v)));
}
