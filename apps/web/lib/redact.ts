// Span post-processing and rendering. A line-for-line port of redactd/post.py (finalize chain) and
// redactd/vault.py (render / restore / leak check). Keep them in step: tests/test_rule_parity.py runs both
// implementations on the same inputs and requires identical output.
// Only ASCII character classes are used for boundary logic so Python and JavaScript agree.
import { SPEC } from "./rules.ts";
import { analyse, fieldSpans, FIELD_WHY, roleAt, type Range } from "./structure.ts";
import { DEFAULT_OPTIONS, type Options, type OutputStyle, type PiiType, type Span } from "./types.ts";

const LEX = SPEC.lexicon;
const isLetter = (c: string) => (c >= "a" && c <= "z") || (c >= "A" && c <= "Z");
const isDigit = (c: string) => c >= "0" && c <= "9";
const isUpper = (c: string) => c.toUpperCase() === c && c.toLowerCase() !== c;
const hasDigit = (v: string) => /[0-9]/.test(v);
const hasAlnum = (v: string) => /[A-Za-z0-9\u0080-￿]/.test(v);
const WS = " \t\n\r\f\v ";
const TRIM_CHARS = WS + ",;:";
const strip = (v: string) => { let a = 0, b = v.length; while (a < b && WS.includes(v[a])) a++; while (b > a && WS.includes(v[b - 1])) b--; return v.slice(a, b); };

/** Tokenizer offsets can include a leading space or trailing punctuation. Never strip brackets:
 *  that once turned "(415)" into "([CONTACT_2]". */
export function trimBounds(text: string, s: number, e: number): [number, number] {
  while (s < e && TRIM_CHARS.includes(text[s])) s++;
  while (e > s && TRIM_CHARS.includes(text[e - 1])) e--;
  return [s, e];
}

/** A finding that cuts a run of digits, or a run of letters, is widened to the whole run (mirrors post.snap_digits). */
export function snapDigits(text: string, s: number, e: number): [number, number] {
  if (s < e) {
    for (const same of [isDigit, isLetter]) {
      if (same(text[s])) while (s > 0 && same(text[s - 1])) s--;
      if (same(text[e - 1])) while (e < text.length && same(text[e])) e++;
    }
  }
  return [s, e];
}

/** Every place `v` occurs as a value. Letters-only values must not be glued to other letters ("Art" does not match
 *  inside "Article"); short numeric values must not be glued to other digits. Longer values that contain digits
 *  match anywhere, so identifiers glued to text (SWIFT/FIX fields) are still caught. */
export function occurrences(text: string, v: string): [number, number][] {
  if (!v) return [];
  const digit = hasDigit(v), n = v.length, out: [number, number][] = [];
  let i = text.indexOf(v);
  while (i >= 0) {
    const j = i + n;
    let ok = true;
    if (!digit) {
      if (isLetter(v[0]) && i > 0 && isLetter(text[i - 1])) ok = false;
      if (isLetter(v[n - 1]) && j < text.length && isLetter(text[j])) ok = false;
    } else if (n < 6) {
      if (isDigit(v[0]) && i > 0 && isDigit(text[i - 1])) ok = false;
      if (isDigit(v[n - 1]) && j < text.length && isDigit(text[j])) ok = false;
    }
    if (ok) { out.push([i, j]); i = text.indexOf(v, j); } else i = text.indexOf(v, i + 1);
  }
  return out;
}

function boundaryOk(text: string, v: string, i: number, j: number, digit: boolean): boolean {
  const n = j - i;
  if (!digit) {
    if (isLetter(v[0]) && i > 0 && isLetter(text[i - 1])) return false;
    if (isLetter(v[n - 1]) && j < text.length && isLetter(text[j])) return false;
  } else if (n < 6) {
    if (isDigit(v[0]) && i > 0 && isDigit(text[i - 1])) return false;
    if (isDigit(v[n - 1]) && j < text.length && isDigit(text[j])) return false;
  }
  return true;
}

/** occurrences() for many values in ONE pass over the text: [start, end, index into values], ordered by start,
 *  then by value order. Same result per value as occurrences(). */
export function occurrencesMany(text: string, values: string[]): [number, number, number][] {
  const K = 4, byKey = new Map<string, number[]>(), lensSet = new Set<number>();
  values.forEach((v, k) => {
    if (v.length < 2) return;
    const key = v.slice(0, K); lensSet.add(key.length);
    const a = byKey.get(key); if (a) a.push(k); else byKey.set(key, [k]);
  });
  const out: [number, number, number][] = [];
  if (!byKey.size) return out;
  const lens = [...lensSet].sort((a, b) => a - b), digit = values.map(hasDigit), nxt = new Array<number>(values.length).fill(0), L = text.length;
  for (let i = 0; i < L; i++) {
    for (const kl of lens) {
      if (i + kl > L) break;
      const cand = byKey.get(text.substr(i, kl));
      if (!cand) continue;
      for (const k of cand) {
        const v = values[k], j = i + v.length;
        if (i < nxt[k] || j > L || !text.startsWith(v, i)) continue;
        if (boundaryOk(text, v, i, j, digit[k])) { out.push([i, j, k]); nxt[k] = j; }
      }
    }
  }
  return out;
}

// ---------------------------------------------------------------- merge
const mk = (start: number, end: number, type: PiiType, source: string, score: number | null, label: string | null | undefined, why: string[], sources: string[]): Span =>
  ({ start, end, type, source, score, label: label ?? null, why, sources });

/** Union overlapping spans. Type: a rule covering at least half of the union wins; otherwise the longest member. */
export function mergeSpans(text: string, spans: Span[]): Span[] {
  const sorted = spans.filter((s) => s.end > s.start).map((s, i) => [s, i] as const)
    .sort((a, b) => a[0].start - b[0].start || a[0].end - b[0].end || a[1] - b[1]).map(([s]) => s);
  const groups: Span[][] = [];
  let end = -1;
  for (const s of sorted) {
    if (groups.length && s.start < end) { groups[groups.length - 1].push(s); end = Math.max(end, s.end); }
    else { groups.push([s]); end = s.end; }
  }
  return groups.map((g) => {
    const a = g[0].start, b = Math.max(...g.map((x) => x.end));
    let best: Span | null = null;
    for (const x of g) if (x.source === "rules" && 2 * (x.end - x.start) >= b - a && (!best || x.end - x.start > best.end - best.start)) best = x;
    // longest model finding; on equal length the more specific category wins (Health info over Demographics)
    const spec = (t: string) => (t === "HEALTH" ? 1 : 0);
    if (!best) for (const x of g) if (!best || x.end - x.start > best.end - best.start || (x.end - x.start === best.end - best.start && spec(x.type) > spec(best.type))) best = x;
    const scores = g.filter((x) => x.score !== null && x.score !== undefined).map((x) => x.score as number);
    const sources: string[] = [], why: string[] = [];
    for (const x of g) {
      for (const src of x.sources?.length ? x.sources : [x.source]) if (!sources.includes(src)) sources.push(src);
      for (const w of x.why ?? []) if (!why.includes(w)) why.push(w);
    }
    return mk(a, b, best!.type, best!.source, scores.length ? Math.max(...scores) : null, best!.label, why, sources);
  });
}

// ---------------------------------------------------------------- precision filters
export function normTerm(v: string): string {
  v = strip(v.replace(/[ \t\n\r\f\v]+/g, " ")).toLowerCase();
  while (v && ".,;:".includes(v[v.length - 1])) v = v.slice(0, -1);
  if (v.startsWith("the ")) v = v.slice(4);
  return v;
}
const PUBLIC_RX = new RegExp(`^(?:${LEX.public_body_pattern})$`, "i");
const NONPERSONAL_DATE_RX = new RegExp(`^(?:${LEX.nonpersonal_date_pattern})$`, "i");
const ORG_ALLOW = new Set<string>(LEX.org_allowlist), GENERIC = new Set<string>(LEX.generic_terms);
export const isPublicBody = (v: string) => { const n = normTerm(v); return ORG_ALLOW.has(n) || PUBLIC_RX.test(n); };
export const isNonpersonalDate = (v: string) => NONPERSONAL_DATE_RX.test(strip(v));

const DATE_CUE_RX = new RegExp(LEX.date_cue_pattern, "i");
const DURATION_RX = new RegExp(`^(?:${LEX.duration_pattern})$`, "i");
const LABEL_RX = /^(?:[A-Za-z]|[A-Z]+(?: [A-Z]+)*)$/;   // "CVV", "SWIFT BIC", "D"
/** Shape checks for findings that ONLY a model made (no rule agrees). Mirrors redactd/post.py implausible(). */
export function implausible(v: string, sp: Span): boolean {
  if (sp.source === "rules" || (sp.sources ?? []).includes("rules")) return false;
  if ((sp.why ?? []).includes(TRIM_WHY)) return false;   // a value cut off a field name ("?32JOHN DOE" -> "JOHN DOE") is not a label
  v = strip(v);
  if (sp.type === "DATE") return !DATE_CUE_RX.test(v) || DURATION_RX.test(v);
  if (sp.type === "SECRET") return LABEL_RX.test(v);
  return false;
}

function passesFilters(text: string, sp: Span, o: Options, allow: Set<string>): boolean {
  const v = text.slice(sp.start, sp.end);
  if (!hasAlnum(v)) return false;
  if (o.excludeTypes.includes(sp.type)) return false;
  if (allow.size && allow.has(normTerm(v))) return false;
  if (sp.source === "manual" || sp.source === "custom") return true;
  if (GENERIC.has(normTerm(v)) && !(sp.type === "NAME" && v.length > 0 && isUpper(v[0]) && COMMON.has(normTerm(v)))) return false;   // "Banks" can be a surname
  if (o.orgAllowlist && sp.type === "ORG" && isPublicBody(v)) return false;
  if (o.dropNonpersonalDates && sp.type === "DATE" && isNonpersonalDate(v)) return false;
  if (implausible(v, sp)) return false;
  return true;
}
function aboveThreshold(sp: Span, o: Options): boolean {
  if (sp.score === null || sp.score === undefined) return true;
  const table = (o.thresholds ?? LEX.thresholds) as Record<string, Record<string, number>>;
  return sp.score >= Math.max(table[sp.source]?.[sp.type] ?? 0, 0);
}

/** Drop model findings that no rule and no other model overlaps, when their score is under the per-label "solo" threshold. */
function dropUnsupported(spans: Span[], o: Options): Span[] {
  const table = (o.soloThresholds ?? LEX.solo_thresholds) as Record<string, Record<string, number>>;
  if (!Object.keys(table).length) return spans;
  const byOther = new Map<string, { starts: number[]; pmax: number[] }>();
  const others = (src: string) => {
    let v = byOther.get(src);
    if (!v) {
      const xs = spans.filter((x) => x.source !== src).map((x) => [x.start, x.end] as const).sort((a, b) => a[0] - b[0] || a[1] - b[1]);
      const pmax: number[] = [];
      let m = -1;
      for (const [, b] of xs) { m = Math.max(m, b); pmax.push(m); }
      v = { starts: xs.map((x) => x[0]), pmax }; byOther.set(src, v);
    }
    return v;
  };
  return spans.filter((sp) => {
    const th = sp.score === null || sp.score === undefined ? 0 : table[sp.source]?.[sp.label ?? ""] ?? 0;
    if (!(th > 0 && (sp.score as number) < th)) return true;
    const { starts, pmax } = others(sp.source);
    let lo = 0, hi = starts.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (starts[mid] < sp.end) lo = mid + 1; else hi = mid; }
    return lo > 0 && pmax[lo - 1] > sp.start;
  });
}

// ---------------------------------------------------------------- propagation (consistency + coreference)
const POSSESSIVE = /['’]s$/;
const STOP = new Set<string>(LEX.name_part_stop), COMMON = new Set<string>(LEX.common_word_names);
const stripEdge = (p: string) => { let a = 0, b = p.length; const ch = ".,;:()\"'"; while (a < b && ch.includes(p[a])) a++; while (b > a && ch.includes(p[b - 1])) b--; return p.slice(a, b); };

export function nameParts(v: string): string[] {
  const base = v.replace(POSSESSIVE, ""), parts: string[] = [];
  for (const raw of base.split(/[ \t\n\r\f\v,]+/)) {
    const p = stripEdge(raw).replace(POSSESSIVE, "");
    if (p) parts.push(p);
  }
  return parts;
}

/** Other ways a detected person name is written: its parts, ALL-CAPS forms, and initials. */
export function nameVariants(v: string): [string, string][] {
  const out: [string, string][] = [], seen = new Set([v]);
  const add = (s: string, why: string) => { if (!seen.has(s) && s.length >= 2) { seen.add(s); out.push([s, why]); } };
  const base = v.replace(POSSESSIVE, "");
  if (base.length >= 3) add(base, "possessive form of a detected name");
  const parts = nameParts(v).filter((p) => !STOP.has(p.toLowerCase()));
  for (const p of parts) if (p.length >= 3 && isUpper(p[0])) add(p, "part of a detected name");
  if (base.length >= 5 && base.toUpperCase() !== base) add(base.toUpperCase(), "detected name in capitals");
  for (const p of parts) if (p.length >= 4 && isUpper(p[0]) && p.toUpperCase() !== p && !COMMON.has(p.toLowerCase())) add(p.toUpperCase(), "part of a detected name in capitals");
  const alpha = alphaParts(parts);
  if (alpha.length >= 2) {
    const f = alpha[0], l = alpha[alpha.length - 1];
    for (const s of [`${f[0]}. ${l}`, `${f[0]}.${l}`, `${f[0]} ${l}`]) add(s, "initial + surname of a detected name");
    const ini = alpha.map((p) => p[0]).join("");
    if (ini.length >= 2 && ini.length <= 4) add(ini, "initials of a detected name");
  }
  // H13 (EXP-005): "Last, First" reorder + dotted initials
  const given = givenFirst(v), order = given.length ? given : alpha;
  if (order.length >= 2) {
    const f = order[0], l = order[order.length - 1];
    for (const s of [`${f[0]}. ${l}`, `${f[0]}.${l}`, `${f[0]} ${l}`]) add(s, "initial + surname of a detected name");
    const ini = order.map((p) => p[0]);
    if (ini.length >= 2 && ini.length <= 4) {
      add(ini.join(""), "initials of a detected name");
      add(ini.join(".") + ".", "initials of a detected name"); add(ini.join(". ") + ".", "initials of a detected name");
    }
  }
  return out;
}

function alphaParts(parts: string[]): string[] {
  return parts.filter((p) => p.length >= 2 && p[0] >= "A" && p[0] <= "Z" && Array.from(p).every((c) => isLetter(c) || c === "-" || c === "'"));
}

/** "Doe, Jane [Ann]" -> ["Jane", "Ann", "Doe"]; [] when the name is not written surname-first (one comma, both sides). */
function givenFirst(v: string): string[] {
  const base = v.replace(POSSESSIVE, "");
  const bits = base.split(",");
  if (bits.length !== 2) return [];
  const h = alphaParts(nameParts(bits[0]).filter((p) => !STOP.has(p.toLowerCase())));
  const t = alphaParts(nameParts(bits[1]).filter((p) => !STOP.has(p.toLowerCase())));
  return h.length && t.length ? [...t, ...h] : [];
}

/** Short forms of a detected person's given name (mirror of post.nickname_variants): a 3-5 letter proper prefix of a
 *  given name of 5+ letters, optionally + "i" / "y" / "ie". Common words and name stop-words excluded. */
export function nicknameVariants(v: string): string[] {
  const given = givenFirst(v), order = given.length ? given : alphaParts(nameParts(v).filter((p) => !STOP.has(p.toLowerCase())));
  if (order.length < 2) return [];
  const f = order[0], cp = Array.from(f);
  if (cp.length < 5 || !cp.every(isLetter) || f.toUpperCase() === f) return [];
  const out: string[] = [];
  for (let k = 3; k <= Math.min(5, cp.length - 1); k++) {
    for (const suf of ["", "i", "y", "ie"]) {
      const s = cp.slice(0, k).join("") + suf;
      if (s === f || Array.from(s).length >= cp.length || out.includes(s)) continue;
      const low = s.toLowerCase();
      if (COMMON.has(low) || STOP.has(low) || GENERIC.has(low)) continue;
      out.push(s);
    }
  }
  return out;
}

const EMAIL = /(?<![\w.+-])[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63}){1,8}/g, HANDLE = /[A-Za-z0-9._-]+/g;

/** Redact every other occurrence of each detected value, plus the coreferent forms of person names. */
export function propagate(text: string, spans: Span[], minLen = 3): Span[] {
  const extra: Span[] = [], seen = new Set<string>(), handleParts: string[] = [];
  const needles: string[] = [], meta: [PiiType, string | null | undefined, string][] = [];
  for (const sp of spans) {
    const v = text.slice(sp.start, sp.end), key = sp.type + "\u0000" + v;
    if (v.length < minLen || seen.has(key)) continue;
    seen.add(key);
    needles.push(v); meta.push([sp.type, sp.label, "same value as another finding"]);
    if (sp.type === "NAME") {
      for (const [s, why] of nameVariants(v)) { needles.push(s); meta.push(["NAME", sp.label, why]); }
      for (const s of nicknameVariants(v)) { needles.push(s); meta.push(["NAME", sp.label, "short form of a detected first name"]); }
      for (const p of nameParts(v)) {
        const low = p.toLowerCase();
        if (p.length >= 5 && !STOP.has(low) && !COMMON.has(low) && Array.from(p).every(isLetter) && !handleParts.includes(low)) handleParts.push(low);
      }
    }
  }
  for (const [a, b, k] of occurrencesMany(text, needles)) extra.push(mk(a, b, meta[k][0], "propagated", null, meta[k][1], [meta[k][2]], ["propagated"]));
  if (handleParts.length) {
    for (const m of text.matchAll(EMAIL)) {
      const local = m[0].split("@")[0].toLowerCase();
      if (handleParts.some((p) => local.includes(p))) extra.push(mk(m.index!, m.index! + m[0].length, "CONTACT", "propagated", null, "email", ["email address contains a detected name"], ["propagated"]));
    }
    for (const m of text.matchAll(HANDLE)) {
      let a = m.index!, b = a + m[0].length;
      while (a < b && "._-".includes(text[a])) a++;
      while (b > a && "._-".includes(text[b - 1])) b--;
      const tok = text.slice(a, b), low = tok.toLowerCase();
      if (/[0-9._]/.test(tok) && /[A-Za-z]/.test(tok) && handleParts.some((p) => low.includes(p)))
        extra.push(mk(a, b, "NAME", "propagated", null, "user_name", ["login or handle contains a detected name"], ["propagated"]));
    }
  }
  // existing findings keep their identity; propagated spans only add coverage (spans are sorted, non-overlapping)
  const covered = (x: Span) => {
    let lo = 0, hi = spans.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (spans[mid].start <= x.start) lo = mid + 1; else hi = mid; }
    return lo > 0 && spans[lo - 1].end >= x.end;
  };
  const fresh = extra.filter((x) => !covered(x));
  return fresh.length ? mergeSpans(text, [...spans, ...fresh]) : spans;
}

// ---------------------------------------------------------------- user terms + keep-last-4
export function applyTerms(text: string, spans: Span[], customTerms: string[], allowTerms: string[]): Span[] {
  const allow = new Set(allowTerms.filter((t) => normTerm(t)).map(normTerm));
  if (allow.size) spans = spans.filter((s) => !allow.has(normTerm(text.slice(s.start, s.end))));
  const extra: Span[] = [];
  let low = text.toLowerCase();
  if (low.length !== text.length) low = text;
  for (const raw of customTerms) {
    const t = normEdges(raw);
    if (t.length < 2) continue;
    const tl = t.toLowerCase();
    for (let i = low.indexOf(tl); i >= 0; i = low.indexOf(tl, i + t.length))
      extra.push(mk(i, i + t.length, "CUSTOM", "custom", null, "custom_term", ["matches one of your custom terms"], ["custom"]));
  }
  return extra.length ? mergeSpans(text, [...spans, ...extra]) : spans;
}
const normEdges = strip;

/** Shrink long financial identifiers so their last four digits stay visible; drop already-masked partials. */
export function keepLast4(text: string, spans: Span[]): Span[] {
  const out: Span[] = [], masked = new Set<string>(LEX.masked_rule_ids);
  for (const sp of spans) {
    if (sp.type !== "FIN_ID") { out.push(sp); continue; }
    if (sp.label && masked.has(sp.label)) continue;
    const v = text.slice(sp.start, sp.end);
    if (Array.from(v).filter(isDigit).length < 8) { out.push(sp); continue; }
    let k = 0, e = sp.end;
    while (e > sp.start && k < 4) {
      e--;
      if (isDigit(text[e])) k++;
      else if (!(text[e] === " " || text[e] === "-")) break;
    }
    if (k === 4) {
      let [a, b] = trimBounds(text, sp.start, e);
      while (b > a && (text[b - 1] === " " || text[b - 1] === "-")) b--;
      if (b > a) out.push(mk(a, b, sp.type, sp.source, sp.score ?? null, sp.label, [...(sp.why ?? []), "last 4 digits kept visible"], sp.sources ?? []));
    } else out.push(sp);
  }
  return out;
}

const PLACEHOLDER = /\[[A-Z_]+_[0-9a-f]+\]/g;
/** Drop findings that sit inside a placeholder the document already contains ("[NAME_1]" from an earlier redaction). */
function outsidePlaceholders(text: string, spans: Span[]): Span[] {
  if (!text.includes("[")) return spans;
  const toks: [number, number][] = [];
  for (const m of text.matchAll(PLACEHOLDER)) toks.push([m.index!, m.index! + m[0].length]);
  if (!toks.length) return spans;
  return spans.filter((sp) => {
    let lo = 0, hi = toks.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (toks[mid][0] <= sp.start) lo = mid + 1; else hi = mid; }
    return !(lo > 0 && sp.end <= toks[lo - 1][1] && sp.source !== "manual" && sp.source !== "custom");
  });
}

/** Zero-leak invariant: any value still being redacted after all filters is redacted at ALL of its occurrences.
 *  Uncovered occurrences are added back; nothing is removed. */
function closeLeaks(text: string, spans: Span[]): Span[] {
  for (let round = 0; round < 2; round++) {
    const vals: string[] = [], types = new Map<string, Span>();
    for (const sp of spans) {
      const v = text.slice(sp.start, sp.end);
      if (v.length >= 3 && !types.has(v)) { types.set(v, sp); vals.push(v); }
    }
    if (!vals.length) return spans;
    let extra: Span[] = [];
    for (const [a, b, k] of occurrencesMany(text, vals)) {
      let lo = 0, hi = spans.length;
      while (lo < hi) { const mid = (lo + hi) >> 1; if (spans[mid].start <= a) lo = mid + 1; else hi = mid; }
      if (lo > 0 && spans[lo - 1].end >= b) continue;
      const src = types.get(vals[k])!;
      extra.push(mk(a, b, src.type, "propagated", null, src.label, ["same value as another finding"], ["propagated"]));
    }
    extra = outsidePlaceholders(text, extra);
    if (!extra.length) return spans;
    spans = mergeSpans(text, [...spans, ...extra]);
  }
  return spans;
}

// ---------------------------------------------------------------- structure: markup names and institution slots
export const TRIM_WHY = "trimmed off a markup name";
const ruled = (sp: Span) => sp.source === "rules" || (sp.sources ?? []).includes("rules");

/** Drop model findings that lie wholly inside markup names; cut the masked characters off partial overlaps and keep the
 *  value pieces. Rule-backed, manual and custom findings are never touched. Mirrors redactd/post.py apply_mask(). */
export function applyMask(text: string, spans: Span[], mask: Range[]): Span[] {
  if (!mask.length) return spans;
  const out: Span[] = [];
  for (const sp of spans) {
    if (ruled(sp) || sp.source === "manual" || sp.source === "custom") { out.push(sp); continue; }
    let lo = 0, hi = mask.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (mask[mid][0] <= sp.start) lo = mid + 1; else hi = mid; }
    let i = Math.max(0, lo - 1); const pieces: [number, number][] = []; let cur = sp.start;
    while (i < mask.length && mask[i][0] < sp.end) {
      const [a, b] = mask[i];
      if (b > cur) { if (a > cur) pieces.push([cur, Math.min(a, sp.end)]); cur = Math.max(cur, b); }
      i++;
    }
    if (cur < sp.end) pieces.push([cur, sp.end]);
    if (pieces.length === 1 && pieces[0][0] === sp.start && pieces[0][1] === sp.end) { out.push(sp); continue; }
    for (const [a0, b0] of pieces) {
      const [a, b] = trimBounds(text, a0, b0);
      if (b > a && hasAlnum(text.slice(a, b))) out.push(mk(a, b, sp.type, sp.source, sp.score ?? null, sp.label, [...(sp.why ?? []), TRIM_WHY], [...(sp.sources ?? [])]));
    }
  }
  return out;
}

/** Mask ranges that no rule finding overlaps (sorted sweep). Mirrors redactd/post.py _unruled_mask(). */
function unruledMask(mask: Range[], rule: Range[]): Range[] {
  rule = [...rule].sort((x, y) => x[0] - y[0] || x[1] - y[1]);
  const pmax: number[] = []; let m = -1;
  for (const [, b] of rule) { m = Math.max(m, b); pmax.push(m); }
  return mask.filter(([a, b]) => {
    let lo = 0, hi = rule.length;
    while (lo < hi) { const mid = (lo + hi) >> 1; if (rule[mid][0] < b) lo = mid + 1; else hi = mid; }
    return lo === 0 || pmax[lo - 1] <= a;
  });
}

const INSTITUTION_KEEP_TYPES = new Set(["NAME", "ORG", "ADDRESS", "FIN_ID", "GOV_ID"]);
/** Findings wholly inside an institution slot: person-name findings become ORG; with institutionIds "keep", names,
 *  addresses and identifiers there are left visible. Mirrors redactd/post.py apply_roles(). */
function applyRoles(spans: Span[], st: ReturnType<typeof analyse>, institutionIds: string): Span[] {
  if (!st.regions.length) return spans;
  const res: Span[] = [];
  for (let sp of spans) {
    const inst = roleAt(st, sp.start, sp.end) === "institution" && roleAt(st, sp.start, sp.start + 1) === "institution"
      && roleAt(st, sp.end - 1, sp.end) === "institution";
    if (inst) {
      if (institutionIds === "keep" && INSTITUTION_KEEP_TYPES.has(sp.type)) continue;
      if (sp.type === "NAME") sp = mk(sp.start, sp.end, "ORG", sp.source, sp.score ?? null, sp.label, [...(sp.why ?? []), "institution slot"], sp.sources ?? []);
    }
    res.push(sp);
  }
  return res;
}

// ---------------------------------------------------------------- the whole post-processing chain
export function finalize(text: string, raw: Span[], opts: Partial<Options> = {}): Span[] {
  const o: Options = { ...DEFAULT_OPTIONS, ...opts };
  const allow = new Set(o.allowTerms.filter((t) => normTerm(t)).map(normTerm));
  // values typed by their field position in NACHA / EDIFACT records: rule-backed findings
  if (o.structure) raw = [...raw, ...fieldSpans(text).map(([a, b, t, lab]) => mk(a, b, t, "rules", null, lab, [FIELD_WHY], ["rules", "structure"]))];
  const kept: Span[] = [];
  for (const sp of raw) {
    let [s, e] = trimBounds(text, sp.start, sp.end);
    if (e <= s || !aboveThreshold(sp, o)) continue;
    if (sp.source !== "manual" && sp.source !== "custom") [s, e] = snapDigits(text, s, e);
    kept.push(mk(s, e, sp.type, sp.source, sp.score ?? null, sp.label, [...(sp.why ?? [])], [...(sp.sources ?? [])]));
  }
  // structure: field names of recognised formats are never redacted (a mask range a rule finding overlaps is dropped from
  // the mask); the mask is applied again after propagation and leak closing so neither can write into a field name
  const st = o.structure ? analyse(text, "vocab", kept.filter(ruled).map((sp) => [sp.start, sp.end] as Range)) : null;
  const mask: Range[] = st ? unruledMask(st.mask, kept.filter(ruled).map((sp) => [sp.start, sp.end] as Range)) : [];
  const merged = mergeSpans(text, dropUnsupported(outsidePlaceholders(text, applyMask(text, kept, mask)), o)).filter((sp) => passesFilters(text, sp, o, allow));
  let out = outsidePlaceholders(text, applyMask(text, propagate(text, merged), mask)).filter((sp) => passesFilters(text, sp, o, allow));
  if (mask.length) out = mergeSpans(text, out);
  out = closeLeaks(text, out);
  // the mask must not re-open a leak: a value still redacted anywhere is redacted at every occurrence, field names included
  if (mask.length) out = closeLeaks(text, applyMask(text, out, mask));
  out = applyTerms(text, out, o.customTerms, o.allowTerms);
  if (st) {
    out = applyRoles(out, st, o.institutionIds);
    // "keep" leaves institution slots visible only for values not redacted anywhere else (zero-leak invariant)
    if (o.institutionIds === "keep") out = closeLeaks(text, out);
  }
  if (o.keepLast4) out = keepLast4(text, out);
  const res: Span[] = [];
  for (const sp of out) {
    const [s, e] = trimBounds(text, sp.start, sp.end);
    if (e > s) res.push({ ...sp, start: s, end: e });
  }
  return res;
}

// ---------------------------------------------------------------- render / restore / leak check (redactd/vault.py)
export interface RenderResult { output: string; vault: Record<string, string>; /** [start, end) of each replacement in `output` */ marks: [number, number][] }

/** Replace each span. placeholder: reversible "[NAME_1]" (same value -> same placeholder); label: "[NAME]"; block: six full-block characters. */
export function render(text: string, spans: Span[], style: OutputStyle = "placeholder"): RenderResult {
  const merged = mergeSpans(text, spans);
  const out: string[] = [], vault: Record<string, string> = {}, counters: Record<string, number> = {}, seen = new Map<string, string>();
  const marks: [number, number][] = [];
  const taken = new Set(text.match(PLACEHOLDER) ?? []);   // placeholders the document already contains must not be reused
  let last = 0, len = 0;
  for (const sp of merged) {
    const val = text.slice(sp.start, sp.end), key = sp.type + "\u0000" + val;
    let ph = seen.get(key);
    if (!ph) {
      counters[sp.type] = (counters[sp.type] ?? 0) + 1;
      while (taken.has(`[${sp.type}_${counters[sp.type]}]`)) counters[sp.type]++;
      ph = `[${sp.type}_${counters[sp.type]}]`; seen.set(key, ph); vault[ph] = val;
    }
    const rep = style === "placeholder" ? ph : style === "label" ? `[${sp.type}]` : "█".repeat(6);
    const before = text.slice(last, sp.start);
    out.push(before, rep); len += before.length; marks.push([len, len + rep.length]); len += rep.length; last = sp.end;
  }
  out.push(text.slice(last));
  return { output: out.join(""), vault, marks };
}

export function restore(text: string, vault: Record<string, string>): string {
  return text.replace(/\[[A-Z_]+_[0-9a-f]+\]/g, (m) => (Object.prototype.hasOwnProperty.call(vault, m) ? vault[m] : m));
}

/** Values that were redacted but still occur in the output. `kept` lists output regions the user chose to keep
 *  (rejected findings); a value inside one of those is intentional, not a leak. */
export function leakCheck(output: string, values: string[], kept: [number, number][] = []): string[] {
  const vals = [...new Set(values)].filter((v) => v.length >= 3).sort();
  const leaks = new Set<string>();
  // a value that matches inside one of OUR replacement tokens ("ORG" inside "[ORG_1]") is not a leak
  const toks: [number, number][] = [];
  for (const m of output.matchAll(/\[[A-Z][A-Z_]*(?:_[0-9a-f]+)?\]/g)) toks.push([m.index!, m.index! + m[0].length]);
  kept = [...kept, ...toks].sort((x, y) => x[0] - y[0] || x[1] - y[1]);
  let ki = 0;   // kept regions are sorted by start; matches arrive sorted by start
  for (const [a, b, k] of occurrencesMany(output, vals)) {
    while (ki < kept.length && kept[ki][1] <= a) ki++;
    let inside = false;
    for (let x = ki; x < kept.length && kept[x][0] <= a; x++) if (b <= kept[x][1]) { inside = true; break; }
    if (!inside) leaks.add(vals[k]);
  }
  return [...leaks].sort();
}

// ---------------------------------------------------------------- offsets: API (code points) <-> JS (UTF-16)
/** Convert spans between Unicode code-point offsets (Python) and UTF-16 offsets (JS). No-op for BMP-only text. */
export function convertOffsets<T extends { start: number; end: number }>(text: string, spans: T[], to: "utf16" | "codepoint"): T[] {
  if (!/[\ud800-\udbff]/.test(text)) return spans;
  const cpToU16: number[] = [], u16ToCp = new Array<number>(text.length + 1);
  let cp = 0;
  for (let i = 0; i < text.length; cp++) {
    cpToU16.push(i); u16ToCp[i] = cp;
    const pair = text.charCodeAt(i) >= 0xd800 && text.charCodeAt(i) <= 0xdbff && i + 1 < text.length && text.charCodeAt(i + 1) >= 0xdc00 && text.charCodeAt(i + 1) <= 0xdfff;
    if (pair) u16ToCp[i + 1] = cp;
    i += pair ? 2 : 1;
  }
  cpToU16.push(text.length); u16ToCp[text.length] = cp;
  const f = to === "utf16" ? (x: number) => cpToU16[Math.min(x, cpToU16.length - 1)] : (x: number) => u16ToCp[Math.min(x, text.length)];
  return spans.map((s) => ({ ...s, start: f(s.start), end: f(s.end) }));
}

/** Replacement string for each finding (indexed by position in `spans`, which must be sorted and non-overlapping):
 *  the same strings render() would write. Rejected findings get "". Used by the diff view. */
export function replacementsFor(text: string, spans: (Span & { accepted?: boolean })[], style: OutputStyle): string[] {
  const counters: Record<string, number> = {}, seen = new Map<string, string>(), taken = new Set(text.match(PLACEHOLDER) ?? []);
  return spans.map((sp) => {
    if (sp.accepted === false) return "";
    if (style === "block") return "█".repeat(6);
    if (style === "label") return `[${sp.type}]`;
    const key = sp.type + "\u0000" + text.slice(sp.start, sp.end);
    let ph = seen.get(key);
    if (!ph) {
      counters[sp.type] = (counters[sp.type] ?? 0) + 1;
      while (taken.has(`[${sp.type}_${counters[sp.type]}]`)) counters[sp.type]++;
      ph = `[${sp.type}_${counters[sp.type]}]`; seen.set(key, ph);
    }
    return ph;
  });
}
