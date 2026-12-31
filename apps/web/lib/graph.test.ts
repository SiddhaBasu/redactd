import { test } from "node:test";
import assert from "node:assert/strict";
import { people, personWarnings, type Found } from "./graph.ts";
import { sentences } from "./identify.ts";
import type { PiiType } from "./types.ts";

const find = (text: string, list: [string, PiiType][]): Found[] => {
  let from = 0;
  return list.map(([v, type]) => { const start = text.indexOf(v, from); assert.ok(start >= 0, v); from = start + v.length; return { start, end: from, type }; });
};
const DOC = "Dana Reyes joined the Boise plant in May. She is our only female welder.";
const FOUND: [string, PiiType][] = [["Dana Reyes", "NAME"], ["Boise", "ADDRESS"], ["May", "DATE"], ["female welder", "DEMOGRAPHIC"]];

test("details from a later sentence reach the person through the pronoun", () => {
  const f = find(DOC, FOUND), [p] = people(DOC, f);
  assert.equal(p.name, "Dana Reyes");
  assert.equal(p.details.length, 3);
  const [w] = personWarnings(DOC, f, () => true);
  assert.equal(w.name, "Dana Reyes");
  assert.match(w.why, /our only/);
});

test("without a uniqueness cue, hidden details raise nothing and visible ones do", () => {
  const t = "Dana works at Acme in Boise. She is a welder.";
  const f = find(t, [["Dana", "NAME"], ["Acme", "ORG"], ["Boise", "ADDRESS"], ["welder", "DEMOGRAPHIC"]]);
  assert.equal(personWarnings(t, f, () => true).length, 0);
  assert.equal(personWarnings(t, f, () => false).length, 1);
});

test("spellings of one name are one person, and each keeps their own details", () => {
  const t = "Ms. Reyes met Omar Aziz, a welder. Dana Reyes is a nurse. Reyes lives in Leeds.";
  const f = find(t, [["Reyes", "NAME"], ["Omar Aziz", "NAME"], ["welder", "DEMOGRAPHIC"], ["Dana Reyes", "NAME"], ["nurse", "DEMOGRAPHIC"], ["Reyes", "NAME"], ["Leeds", "ADDRESS"]]);
  const got = people(t, f);
  assert.deepEqual(got.map((p) => [p.name, p.details.map((d) => t.slice(d.start, d.end))]), [["Dana Reyes", ["nurse", "Leeds"]], ["Omar Aziz", ["welder"]]]);
});

test("a pronoun does not reach across paragraphs, and a title does not end a sentence", () => {
  const t = "Dana is here.\n\nShe is a welder.";
  assert.equal(people(t, find(t, [["Dana", "NAME"], ["welder", "DEMOGRAPHIC"]]))[0].details.length, 0);
  assert.equal(sentences("Ask Ms. Reyes today. Then go.").length, 2);
});

test("an initial is a name when it is all there is", () => {
  const t = "Mr B was there. B left early.";
  assert.equal(people(t, find(t, [["B", "NAME"], ["B", "NAME"]])).length, 1);
});
