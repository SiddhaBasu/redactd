import { test } from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { batchReport, buildBatch, outputNames, renderBatch, type ScannedDoc } from "./bulk.ts";
import { restore } from "./redact.ts";
import { zip } from "./zip.ts";
import type { PiiType, Span } from "./types.ts";

const span = (text: string, value: string, type: PiiType, score: number | null = null): Span => {
  const start = text.indexOf(value);
  assert.ok(start >= 0, value);
  return { start, end: start + value.length, type, source: score === null ? "rules" : "gliner", score, label: null, why: [], sources: [score === null ? "rules" : "gliner"] };
};
const A = "Claimant: Daniel Okafor, daniel@mail.example. Paid on 3 March 2027.";
const B = "Daniel Okafor asked for a refund. Reply to daniel@mail.example by 3 March 2027.";
const C = "Nothing about anyone here.";
const docs: ScannedDoc[] = [
  { id: 1, name: "a.txt", text: A, spans: [span(A, "Daniel Okafor", "NAME", 0.9), span(A, "daniel@mail.example", "CONTACT"), span(A, "3 March 2027", "DATE")] },
  { id: 2, name: "b.pdf", text: B, spans: [span(B, "daniel@mail.example", "CONTACT")] },
  { id: 3, name: "c.txt", text: C, spans: [] },
];

test("a value found in one file is redacted in all, with the same placeholder and one key", () => {
  const batch = buildBatch(docs);
  assert.equal(batch.docs[1].carried, 1, "the name the scan missed in b");
  const { outputs, vault } = renderBatch(batch, new Set(), "placeholder");
  assert.match(outputs[0].output, /Claimant: \[NAME_1\], \[CONTACT_1\]\. Paid on \[DATE_1\]/);
  assert.ok(outputs[1].output.startsWith("[NAME_1] asked for a refund. Reply to [CONTACT_1]"));
  assert.ok(outputs[1].output.includes("3 March 2027"), "dates are not carried between files");
  assert.deepEqual(outputs.map((o) => o.leaks), [[], [], []]);
  assert.equal(restore(outputs[0].output, vault), A);
  assert.equal(restore(outputs[1].output, vault), B);
});

test("keeping a value keeps it in every file without a leak warning", () => {
  const { outputs, vault } = renderBatch(buildBatch(docs), new Set(["Daniel Okafor"]), "placeholder");
  assert.ok(outputs[0].output.includes("Daniel Okafor") && outputs[1].output.includes("Daniel Okafor"));
  assert.deepEqual(outputs.map((o) => o.leaks), [[], [], []]);
  assert.ok(!Object.values(vault).includes("Daniel Okafor"));
});

test("an added term applies to every file; numbering avoids placeholders any file already has", () => {
  const t = "Old [NAME_1] note about Project Falcon.";
  const { outputs } = renderBatch(buildBatch([...docs, { id: 4, name: "d.txt", text: t, spans: [] }], ["Project Falcon"]), new Set(), "placeholder");
  assert.equal(outputs[3].output, "Old [NAME_1] note about [CUSTOM_1].");
  assert.ok(outputs[0].output.includes("[NAME_2]"));
});

test("one value has one type across files", () => {
  const x = "Jordan wrote.", y = "Jordan and Jordan again.";
  const batch = buildBatch([{ id: 1, name: "x", text: x, spans: [span(x, "Jordan", "ADDRESS", 0.5)] }, { id: 2, name: "y", text: y, spans: [span(y, "Jordan", "NAME", 0.9)] }]);
  assert.equal(batch.values.length, 1);
  assert.equal(batch.values[0].count, 3);
  assert.equal(batch.values[0].unsure, true);
});

test("output names are numbered or unique, and binary formats become text", () => {
  assert.deepEqual(outputNames(["Priya.pdf", "b.csv"], true), ["document-01-redacted.txt", "document-02-redacted.csv"]);
  assert.deepEqual(outputNames(["a.txt", "../x/a.txt", "a.pdf"], false), ["a-redacted.txt", "a-redacted-2.txt", "a-redacted-3.txt"]);
});

test("the report has counts and no values", () => {
  const batch = buildBatch(docs), { outputs } = renderBatch(batch, new Set(), "placeholder");
  const r = batchReport({ outputs, names: outputNames(docs.map((d) => d.name), true), failed: [{ name: "file 4", reason: "too large" }], values: batch.values, kept: new Set(), date: new Date(0) });
  assert.ok(r.includes("NAME: 1") && r.includes("Not processed: too large"));
  for (const v of batch.values) assert.ok(!r.includes(v.value), v.value);
});

test("the zip opens in a standard reader with names and contents intact", () => {
  const files = [{ name: "one-redacted.txt", text: "[NAME_1] héllo 漢字\n" }, { name: "rapport-é.csv", text: "" }];
  const path = join(mkdtempSync(join(tmpdir(), "zip-")), "t.zip");
  writeFileSync(path, zip(files));
  const out = execFileSync("python3", ["-c", "import json,sys,zipfile; z=zipfile.ZipFile(sys.argv[1]); assert z.testzip() is None; print(json.dumps([{'name':n,'text':z.read(n).decode()} for n in z.namelist()]))", path], { encoding: "utf8" });
  assert.deepEqual(JSON.parse(out), files);
});
