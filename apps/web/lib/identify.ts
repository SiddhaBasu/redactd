// "May identify someone": sentences where no single word is private but the combination can point to one person
// ("the only female welder on the night shift at the Boise plant"). A review warning only: nothing is hidden by it,
// because the app cannot know whether there is one such person or fifty.
import type { PiiType, ReviewSpan } from "./types.ts";

/** Kinds of finding that describe a person without naming them, with the words used in the warning. */
export const SORTS: Partial<Record<PiiType, string>> = { DEMOGRAPHIC: "a personal detail", HEALTH: "health", ADDRESS: "a place", ORG: "an organisation", DATE: "a date" };
/** Words that say there are few such people. Without one, a sentence needs several details left visible. */
export const CUE = /\b(?:the only|(?:our|my|their|his|her) only|only \w+ (?:who|in|on|at)|the sole|the one who|you know the one|there is one|there's one|one of (?:only )?(?:two|three)|the (?:youngest|oldest|newest)|the first (?:woman|man|person|female|male))\b/i;

export interface Identifying { start: number; end: number; why: string; key: string }

const TITLE_END = /\b(?:Mr|Mrs|Ms|Dr|Prof|St)\.$/;

export function sentences(text: string): [number, number][] {
  const out: [number, number][] = [];
  const re = /[^.!?\n]+(?:[.!?]+(?!\s|$)[^.!?\n]*)*[.!?]*/g;      // a full stop inside a token (a.b) does not end it
  for (let m = re.exec(text); m; m = re.exec(text)) {
    const lead = m[0].length - m[0].trimStart().length, s = m.index + lead, e = m.index + m[0].trimEnd().length;
    if (e <= s) continue;
    const prev = out[out.length - 1];
    // "Ms. Reyes": the full stop after a title does not end the sentence
    if (prev && TITLE_END.test(text.slice(prev[0], prev[1])) && !text.slice(prev[1], s).includes("\n")) prev[1] = e;
    else out.push([s, e]);
  }
  return out;
}

export function identifying(text: string, spans: ReviewSpan[], limit = 20): Identifying[] {
  const sorted = spans.slice().sort((a, b) => a.start - b.start), out: Identifying[] = [];
  let k = 0;
  for (const [s, e] of sentences(text)) {
    while (k < sorted.length && sorted[k].end <= s) k++;
    const inside: ReviewSpan[] = [];
    for (let i = k; i < sorted.length && sorted[i].start < e; i++) inside.push(sorted[i]);
    if (!inside.length || inside.some((x) => x.accepted && x.start <= s && x.end >= e)) continue;     // already hidden whole
    const found = inside.filter((x) => SORTS[x.type]);
    const cue = CUE.exec(text.slice(s, e))?.[0];
    const shown = [...new Set(found.filter((x) => !x.accepted).map((x) => x.type))];
    // without a cue: three sorts visible, one of them about the person
    const many = shown.length >= 3 && shown.some((t) => t === "DEMOGRAPHIC" || t === "HEALTH");
    if (!(cue && found.some((x) => x.type !== "DATE")) && !many) continue;
    const sorts = [...new Set((cue ? found : found.filter((x) => !x.accepted)).map((x) => SORTS[x.type]!))];
    const why = cue ? `“${cue}” with ${list(sorts)} can point to one person.` : `${list(sorts)} are all visible together and can point to one person.`;
    out.push({ start: s, end: e, why: why[0].toUpperCase() + why.slice(1), key: text.slice(s, e) });
    if (out.length >= limit) break;
  }
  return out;
}
export const list = (xs: string[]) => (xs.length < 2 ? xs.join("") : `${xs.slice(0, -1).join(", ")} and ${xs[xs.length - 1]}`);
