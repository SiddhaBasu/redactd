import { test } from "node:test";
import assert from "node:assert/strict";
import { identifying, sentences } from "./identify.ts";
import type { PiiType, ReviewSpan } from "./types.ts";

const spans = (text: string, found: [string, PiiType, boolean?][]): ReviewSpan[] => found.map(([v, type, accepted = true], id) => {
  const start = text.indexOf(v);
  return { id, start, end: start + v.length, type, accepted, source: "distilled", score: 0.9, label: type, why: [], sources: [] };
});

test("a uniqueness cue with a personal detail warns, even when the detail is hidden", () => {
  const t = "Notes follow. The only female welder on the night shift filed it. Thanks.";
  const got = identifying(t, spans(t, [["female welder", "DEMOGRAPHIC"], ["night shift", "DEMOGRAPHIC"]]));
  assert.deepEqual(got.map((x) => t.slice(x.start, x.end)), ["The only female welder on the night shift filed it."]);
  assert.match(got[0].why, /only/i);
});

test("no warning for an ordinary sentence, a cue without details, or a sentence already hidden whole", () => {
  const t = "Please review it from home. The only way is up.";
  assert.equal(identifying(t, spans(t, [["review", "DEMOGRAPHIC", false], ["home", "DEMOGRAPHIC"]])).length, 0);
  const w = "The only welder left.";
  assert.equal(identifying(w, spans(w, [[w, "DEMOGRAPHIC"]])).length, 0);
});

test("without a cue, three sorts must be left visible", () => {
  const t = "The welder at Acme in Boise complained.";
  const f: [string, PiiType, boolean?][] = [["welder", "DEMOGRAPHIC", false], ["Acme", "ORG", false], ["Boise", "ADDRESS", false]];
  assert.equal(identifying(t, spans(t, f)).length, 1);
  assert.equal(identifying(t, spans(t, [f[0], f[1], ["Boise", "ADDRESS"]])).length, 0);
});

test("sentences keep dotted tokens together and cover lines", () => {
  const t = "Mail a.b@x.com now. Then go\nNext line";
  assert.deepEqual(sentences(t).map(([s, e]) => t.slice(s, e)), ["Mail a.b@x.com now.", "Then go", "Next line"]);
});
