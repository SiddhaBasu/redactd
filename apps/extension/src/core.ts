// What the extension does to text. Detection, merging and placeholders are the website's own code.
import { optionsFor, DEFAULT_POLICY } from "../../web/lib/presets.ts";
import { finalize, numbering, render, restore, type Numbering } from "../../web/lib/redact.ts";
import { detectRules } from "../../web/lib/rules.ts";
import type { Span } from "../../web/lib/types.ts";

export type Vault = Record<string, string>;     // placeholder -> original

export const options = (terms: string[]) => optionsFor({ ...DEFAULT_POLICY, presetId: "llm", customTerms: terms });

/** The numbering rebuilt from what has already been handed out, so that a value keeps its placeholder. */
function resume(vault: Vault, text: string): Numbering {
  const n = numbering([text]);
  for (const [ph, value] of Object.entries(vault)) {
    const m = ph.match(/^\[([A-Z_]+)_(\d+)\]$/);
    if (!m) continue;
    n.vault[ph] = value; n.seen.set(`${m[1]}\u0000${value}`, ph);
    n.counters[m[1] as keyof typeof n.counters] = Math.max(n.counters[m[1] as keyof typeof n.counters] ?? 0, Number(m[2]));
  }
  return n;
}

export interface Redacted { output: string; found: number; vault: Vault }

/** `raw` are findings from the server; without them only the pattern rules run, here. */
export function redact(text: string, vault: Vault, terms: string[], raw?: Span[]): Redacted {
  const spans = finalize(text, raw ?? detectRules(text), options(terms));
  const shared = resume(vault, text);
  const r = render(text, spans, "placeholder", shared);
  return { output: r.output, found: spans.length, vault: r.vault };
}

export const putBack = (text: string, vault: Vault) => restore(text, vault);
