import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { METRICS } from "./metrics.ts";

test("landing page figures match the benchmark baseline", () => {
  const base = JSON.parse(readFileSync(new URL("../../../bench/baseline.json", import.meta.url), "utf8"));
  for (const [mode, key] of [["fast", "rules:all"], ["standard", "standard:all"]] as const) {
    const b = base[key].eval_gretel_fin_holdout, m = METRICS[mode];
    assert.equal(m.direct, +b.direct_r90.toFixed(1), `${mode} direct`);
    assert.equal(m.indirect, +b.indirect_r90.toFixed(1), `${mode} indirect`);
    assert.equal(m.leftReadable, b.gold_direct_in_output, `${mode} left readable`);
    assert.equal(m.precision, +b.char_precision.toFixed(1), `${mode} precision`);
  }
});
