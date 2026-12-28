import assert from "node:assert/strict";
import { test } from "node:test";
import { isColumnar, wrapRows } from "./layout.ts";

test("column-aligned documents keep a monospace font, prose does not", () => {
  assert.ok(isColumnar("a,b,c\n1,2,3\n4,5,6\n"));
  assert.ok(isColumnar("Name        Amount\nJane Doe    100\nAnn Bell    200\n"));
  assert.ok(isColumnar('{"name": "Jane"}'));
  assert.ok(isColumnar("x", "rows.csv"));
  assert.ok(!isColumnar("Dear Maya,\n\nWe are pleased to offer you the role.\nYour first day is 3 March.\n\nKind regards,\nTom"));
});

test("measured wrapping respects the width and the extra room for replacements", () => {
  const text = "alpha beta gamma delta", advance = () => 10;
  assert.equal(wrapRows(text, 220, { advance }).count, 1);
  const rows = wrapRows(text, 220, { advance, extra: (i) => (i === 0 ? 100 : 0) });
  assert.equal(rows.count, 2);
  assert.equal(text.slice(rows.start[1], rows.end[1]), "gamma delta");
});
