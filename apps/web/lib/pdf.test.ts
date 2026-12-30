import { test } from "node:test";
import assert from "node:assert/strict";
import { boxesFor, buildText, imagePdf, offsets, viewBoxes, type TextItem } from "./pdf.ts";

const item = (str: string, x: number, y: number, width: number, hasEOL = false): TextItem => ({ str, transform: [10, 0, 0, 10, x, y], width, fontName: "f", hasEOL });

test("pdf: runs are joined with spaces and line breaks, and keep their offsets", () => {
  const { text, runs } = buildText([[item("Name:", 0, 100, 25), item("Jane Roe", 40, 100, 40, true), item("next", 0, 80, 20)], [item("page two", 0, 100, 40)]]);
  assert.equal(text, "Name: Jane Roe\nnext\n\npage two");
  for (const r of runs) assert.equal(text.slice(r.start, r.end), r.str);
});

test("pdf: character positions follow the font's glyph widths", () => {
  const { runs } = buildText([[item("iiWW", 0, 0, 24)]]);
  const at = offsets(runs[0], new Map([["f", new Map([["i", 200], ["W", 1000]])]]));
  assert.deepEqual(at.map((x) => Math.round(x)), [0, 2, 4, 14, 24]);
});

test("pdf: a box covers its characters with a margin, and only its own page", () => {
  const doc = { ...buildText([[item("call Jane now", 100, 500, 65)]]), widths: new Map([["f", new Map([..."calJnenow "].map((c) => [c, 500]))]]) };
  const [box] = boxesFor(doc, [{ start: 5, end: 9, label: "[NAME_1]" }]);
  const xs = box.quad.map((p) => p[0]), ys = box.quad.map((p) => p[1]);
  assert.ok(Math.min(...xs) < 125 && Math.max(...xs) > 145 && Math.min(...xs) > 120 && Math.max(...xs) < 150, String(xs));
  assert.ok(Math.min(...ys) < 498 && Math.max(...ys) >= 510);
  assert.equal(box.page, 0); assert.equal(box.label, "[NAME_1]");
});

test("pdf: the written file has one image per page and a correct cross-reference table", () => {
  const out = imagePdf([{ jpeg: new Uint8Array([0xff, 0xd8, 0xff, 0xd9]), width: 612, height: 792, px: 1, py: 1 }]);
  const s = Buffer.from(out).toString("latin1"), start = Number(s.match(/startxref\n(\d+)/)![1]);
  assert.ok(s.startsWith("%PDF-") && s.slice(start).startsWith("xref\n0 6\n"));
  [...s.slice(start).matchAll(/(\d{10}) 00000 n/g)].forEach((m, i) => assert.ok(s.slice(Number(m[1])).startsWith(`${i + 1} 0 obj`)));
});

test("ocr: words become text with line breaks, boxes cover whole words, unsure words are listed", async () => {
  const { wordsToText } = await import("./ocr.ts");
  const word = (text: string, x0: number, line: number, confidence = 95) => ({ text, confidence, x0, y0: line * 20, x1: x0 + 40, y1: line * 20 + 10, line, block: 0 });
  const out = wordsToText([[word("Call", 0, 0), word("Jane", 50, 0), word("n0w", 0, 1, 30)]]);
  assert.equal(out.text, "Call Jane\nn0w");
  assert.equal(out.unclear.length, 1);
  const boxes = viewBoxes({ kind: "scan", ...out, data: new Uint8Array(), widths: new Map(), pages: 1, imagePages: [], views: [] }, [{ start: 6, end: 8, label: "x" }]);
  assert.equal(boxes.length, 1);
  assert.ok(boxes[0].quad[0][0] < 50 && boxes[0].quad[1][0] > 90);
});
