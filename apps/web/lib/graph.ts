// The person graph: who each detail belongs to, across sentences. "Dana joined the Boise plant in May. She is our only
// female welder." Hiding "Dana" is not enough: the place, the month and the job are still one person's. Plain code over
// the findings; it only warns, because linking "she" to a name can be wrong and nobody knows how many people share the
// details.
import { CUE, SORTS, list, sentences } from "./identify.ts";
import type { PiiType } from "./types.ts";

export interface Found { start: number; end: number; type: PiiType }
export interface Person {
  name: string;                       // the longest way the document writes them
  mentions: [number, number][];
  details: Found[];
  sentences: number[];                // sentences that mention them by name or pronoun
}
export interface PersonWarning { key: string; name: string; why: string; visible: Found[]; at: Found }

const TITLES = new Set(["mr", "mrs", "ms", "miss", "mx", "dr", "prof", "sir"]);
/** The words that name someone. Single letters count only when there is nothing longer ("Mr B", "Dr S.H."). */
const tokens = (v: string) => {
  const all = v.toLowerCase().replace(/['’]s\b/g, "").split(/[^\p{L}\p{N}-]+/u).filter((w) => w && !TITLES.has(w));
  const long = all.filter((w) => w.length > 1);
  return long.length ? long : all;
};
const PRONOUN = /\b(?:he|she|him|her|his|hers)\b/i;
/** How many sentences back a "he" or "she" may reach for its name. */
const REACH = 3;

export function people(text: string, found: Found[]): Person[] {
  const persons: (Person & { words: Set<string> })[] = [];
  const names = found.filter((f) => f.type === "NAME").sort((a, b) => a.start - b.start);
  const owner = new Map<Found, number>();
  for (const n of names) {
    const value = text.slice(n.start, n.end), words = tokens(value);
    if (!words.length) continue;
    // the same person: one spelling's words are all in the other ("Dana Reyes", "Dana", "Ms Reyes")
    const match = persons.map((p, i) => [p, i] as const).filter(([p]) => words.every((w) => p.words.has(w)) || [...p.words].every((w) => words.includes(w)));
    let i: number;
    if (match.length) {
      i = match.reduce((best, m) => (last(m[0]) > last(best[0]) ? m : best))[1];     // two Danas: the one spoken of last
      words.forEach((w) => persons[i].words.add(w));
      if (value.length > persons[i].name.length) persons[i].name = value;
    } else i = persons.push({ name: value, mentions: [], details: [], sentences: [], words: new Set(words) }) - 1;
    persons[i].mentions.push([n.start, n.end]);
    owner.set(n, i);
  }

  const details = found.filter((f) => SORTS[f.type]).sort((a, b) => a.start - b.start);
  let recent: { person: number; sentence: number } | null = null, prevEnd = 0, ni = 0, di = 0;
  const within = <T extends Found>(xs: T[], from: number, s: number, e: number): [T[], number] => {
    while (from < xs.length && xs[from].start < s) from++;
    let to = from;
    while (to < xs.length && xs[to].start < e) to++;
    return [xs.slice(from, to), to];
  };
  sentences(text).forEach(([s, e], k) => {
    if (/\n\s*\n/.test(text.slice(prevEnd, s))) recent = null;          // a new paragraph starts afresh
    prevEnd = e;
    let inName: Found[], about: Found[];
    [inName, ni] = within(names, ni, s, e);
    [about, di] = within(details, di, s, e);
    const here = inName.filter((n) => owner.has(n));
    const give = (d: Found, i: number) => { persons[i].details.push(d); if (!persons[i].sentences.includes(k)) persons[i].sentences.push(k); };
    if (here.length) {
      here.forEach((n) => { const p = persons[owner.get(n)!]; if (!p.sentences.includes(k)) p.sentences.push(k); });
      // several people: a detail belongs to the name just before it, else to the first one after
      for (const d of about) give(d, owner.get([...here].reverse().find((n) => n.start <= d.start) ?? here[0])!);
      recent = { person: owner.get(here[here.length - 1])!, sentence: k };
    } else if (recent && k - recent.sentence <= REACH && PRONOUN.test(text.slice(s, e))) {
      const i: number = recent.person;
      if (!persons[i].sentences.includes(k)) persons[i].sentences.push(k);
      for (const d of about) give(d, i);
      recent = { person: i, sentence: k };
    }
  });
  return persons.map(({ words: _w, ...p }) => p);
}
const last = (p: Person) => p.mentions[p.mentions.length - 1]?.[0] ?? 0;

/** Whether a finding in `xs` (sorted by start, not overlapping each other) passes `ok` for the range of `f`. */
export function some<T extends Found>(xs: T[], f: Found, ok: (x: T) => boolean): boolean {
  let lo = 0, hi = xs.length;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (xs[mid].end <= f.start) lo = mid + 1; else hi = mid; }
  for (; lo < xs.length && xs[lo].start < f.end; lo++) if (ok(xs[lo])) return true;
  return false;
}

/** People whose details, gathered from more than one sentence, may still point to them after redaction.
 *  `found` is every finding, whatever the mode keeps visible; `hidden` tells which of them will be redacted. */
export function personWarnings(text: string, found: Found[], hidden: (f: Found) => boolean, limit = 10): PersonWarning[] {
  const bounds = sentences(text), out: PersonWarning[] = [];
  if (!bounds.length) return out;
  for (const p of people(text, found)) {
    const at = (d: Found) => {                                          // the sentence holding d
    let lo = 0, hi = bounds.length - 1;
    while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (bounds[mid][0] <= d.start) lo = mid; else hi = mid - 1; }
    return lo;
  };
    if (new Set(p.details.map(at)).size < 2) continue;                  // one sentence is identify.ts's job
    const cue = p.sentences.map((k) => CUE.exec(text.slice(...bounds[k]))?.[0]).find(Boolean);
    const visible = p.details.filter((d) => !hidden(d));
    const sorts = new Set((cue ? p.details : visible).map((d) => d.type));
    const personal = sorts.has("DEMOGRAPHIC") || sorts.has("HEALTH");
    if (!(cue ? sorts.size >= 2 : sorts.size >= 3 && personal && new Set(visible.map(at)).size >= 2)) continue;
    const words = list([...sorts].map((t) => SORTS[t]!));
    out.push({
      key: "person:" + p.name, name: p.name, visible, at: visible[0] ?? p.details[0],
      why: cue ? `“${cue}” together with ${words} from other sentences can point to them.`
        : `${words[0].toUpperCase() + words.slice(1)} from different sentences are still visible and together can point to them.`,
    });
    if (out.length >= limit) break;
  }
  return out;
}
