import { test } from "node:test";
import assert from "node:assert/strict";
import { finalize } from "./redact.ts";
import { DEFAULT_POLICY, optionsFor } from "./presets.ts";
import type { Span } from "./types.ts";

test("strictness drops only unsure findings of the word-level model", () => {
  const t = "Ask Zed Quorl or Vim Brask about it.";
  const raw: Span[] = [{ start: 4, end: 13, type: "NAME", source: "distilled", score: 0.55, sources: ["distilled"] },
    { start: 17, end: 26, type: "NAME", source: "distilled", score: 0.95, sources: ["distilled"] }];
  const values = (strictness: "careful" | "balanced") => finalize(t, raw, optionsFor({ ...DEFAULT_POLICY, strictness })).map((s) => t.slice(s.start, s.end));
  assert.deepEqual(values("careful"), ["Zed Quorl", "Vim Brask"]);
  assert.deepEqual(values("balanced"), ["Vim Brask"]);
});
