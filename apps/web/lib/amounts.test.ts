import assert from "node:assert/strict";
import { test } from "node:test";
import { snapAmounts } from "./redact.ts";

test("a finding that covers part of an amount is widened to all of it", () => {
  for (const [text, marked, expected] of [
    ["Bonus of $12,500 approved.", "$12", "$12,500"], ["Salary is £54,200 a year.", "200", "54,200"],
    ["Total 1,234,567.89 due.", "234", "1,234,567.89"], ["Fee $99.95 charged.", "$99", "$99.95"], ["Rooms 12, 500.", "12", "12"],
  ]) {
    const a = text.indexOf(marked), [s, e] = snapAmounts(text, a, a + marked.length);
    assert.equal(text.slice(s, e), expected, text);
  }
});
