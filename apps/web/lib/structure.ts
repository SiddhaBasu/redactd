// Structure scanner for payment and data formats: a line-for-line port of redactd/structure.py (see its docstring).
// Tables come from structure.generated.json (`python -m redactd.structure --export`); tests/test_rule_parity.py runs
// both scanners on the same documents. Offsets are JS string indices (UTF-16 code units).
import spec from "./structure.generated.json" with { type: "json" };

export const XML_VOCAB: Set<string> = new Set(spec.xml_vocab);
export const KEY_VOCAB: Set<string> = new Set(spec.key_vocab);

export type Role = "party" | "institution";
export type Range = [number, number];
export type Region = [number, number, Role];
export interface Structure { fmt: string[]; mask: Range[]; regions: Region[]; }

const alpha = (c: string) => (c >= "a" && c <= "z") || (c >= "A" && c <= "Z");
const digit = (c: string) => c >= "0" && c <= "9";
const WS = " \t\r\n";
const lower = (s: string) => s.replace(/[A-Z]/g, (c) => String.fromCharCode(c.charCodeAt(0) + 32));
const lstripWS = (s: string) => { let i = 0; while (i < s.length && WS.includes(s[i])) i++; return s.slice(i); };
const stripWS = (s: string) => { let a = 0, b = s.length; while (a < b && WS.includes(s[a])) a++; while (b > a && WS.includes(s[b - 1])) b--; return s.slice(a, b); };
const stripChars = (s: string, cs: string) => { let a = 0, b = s.length; while (a < b && cs.includes(s[a])) a++; while (b > a && cs.includes(s[b - 1])) b--; return s.slice(a, b); };
const count = (s: string, d: string) => s.split(d).length - 1;
const at = (t: string, i: number) => (i < t.length ? t[i] : "");

const ISO_PARTY = new Set(spec.iso_party), ISO_AGENT = new Set(spec.iso_agent), ISO_FREE = new Set(spec.iso_free);
const KEY_PARTY = new Set(spec.key_party), KEY_INST = new Set(spec.key_inst), ACCOUNT_LEAF = new Set(spec.account_leaf);
const NAD_INST = new Set(spec.nad_inst), NAD_PARTY = new Set(spec.nad_party), EDI_QUAL_SEGS = new Set(spec.edi_qual_segs);
const FIX_PARTY_452 = new Set(spec.fix_party_452), FIX_INST_452 = new Set(spec.fix_inst_452);
const FIX_PARTY_803 = new Set(spec.fix_party_803), FIX_INST_803 = new Set(spec.fix_inst_803);

export function snake(k: string): string {
  k = stripWS(k).replace(/([a-z0-9])([A-Z])/g, "$1_$2");
  return stripChars(lower(k.replace(/[ \t\r\n\-.]+/g, "_")), "_");
}
const KEY_VOCAB_LIST = [...KEY_VOCAB].filter((v) => v);
function keyRole(k: string): Role | null {
  k = snake(k);
  if (KEY_INST.has(k) || ["employer", "bank", "institution", "agent"].some((p) => k.startsWith(p + "_"))) return "institution";
  if (KEY_PARTY.has(k) || ["employee", "owner", "customer", "payee", "recipient", "beneficiary"].some((p) => k.startsWith(p + "_"))) return "party";
  return null;
}
function keyInVocab(k: string): boolean {
  k = snake(k);
  return KEY_VOCAB.has(k) || KEY_VOCAB_LIST.some((v) => k.endsWith("_" + v));
}
const localName = (nm: string) => { const p = nm.split(":"); return p[p.length - 1]; };

// ---------------------------------------------------------------- XML
function nameEnd(t: string, i: number): number {
  const n = t.length;
  while (i < n && (alpha(t[i]) || digit(t[i]) || "_:.-".includes(t[i]))) i++;
  return i;
}
type Attr = [number, number, number, number, string];
type Tok = { kind: string; name: string | null; lt: number; gt: number; s: number; e: number; attrs: Attr[] };

function scanXml(t: string, st: Structure, variant: string) {
  const n = t.length; let i = 0; const toks: Tok[] = [];
  while (true) {
    i = t.indexOf("<", i);
    if (i < 0 || i + 1 >= n) break;
    const c = t[i + 1];
    if (c === "?" || c === "!") {
      let j = t.indexOf(">", i); j = j < 0 ? n : j + 1;
      if (t.startsWith("<?xml", i)) toks.push({ kind: "pi", name: null, lt: i, gt: j, s: i, e: j, attrs: [] });
      i = j; continue;
    }
    const close = c === "/"; const s = close ? i + 2 : i + 1;
    if (s >= n || !(alpha(t[s]) || t[s] === "_")) { i++; continue; }
    const e = nameEnd(t, s); const name = t.slice(s, e); const attrs: Attr[] = []; let j = e; let ok = false; let kind = "";
    while (j < n) {
      while (j < n && WS.includes(t[j])) j++;
      if (j < n && t[j] === ">") { j++; ok = true; kind = close ? "close" : "open"; break; }
      if (j + 1 < n && t[j] === "/" && t[j + 1] === ">") { j += 2; ok = true; kind = "self"; break; }
      if (j < n && (alpha(t[j]) || t[j] === "_") && !close) {
        const aS = j; const aE = nameEnd(t, j); j = aE;
        while (j < n && " \t".includes(t[j])) j++;
        if (j < n && t[j] === "=") {
          j++;
          while (j < n && " \t".includes(t[j])) j++;
          if (j < n && "\"'".includes(t[j])) {
            const q = t[j]; const k = t.indexOf(q, j + 1);
            if (k < 0) break;
            attrs.push([aS, aE, j + 1, k, t.slice(aS, aE)]); j = k + 1; continue;
          }
        }
        break;
      }
      break;
    }
    if (!ok) { i++; continue; }
    toks.push({ kind, name, lt: i, gt: j, s, e, attrs }); i = j;
  }
  // pair matching: stack + per-name index of open positions (linear)
  const stack: number[] = []; const byName = new Map<string, number[]>(); const matched = new Set<number>(); let pairs = 0;
  toks.forEach((tk, k) => {
    if (tk.kind === "open") {
      if (!byName.has(tk.name!)) byName.set(tk.name!, []);
      byName.get(tk.name!)!.push(stack.length); stack.push(k);
    } else if (tk.kind === "close") {
      const pos = byName.get(tk.name!);
      if (pos && pos.length) {
        const depth = pos[pos.length - 1]; matched.add(stack[depth]); matched.add(k); pairs++;
        for (const kk of stack.slice(depth)) byName.get(toks[kk].name!)!.pop();
        stack.length = depth;
      }
    }
  });
  const isXml = toks.some((tk) => tk.kind === "pi") || pairs >= 3;
  if (!isXml) return;
  st.fmt.push("xml");
  const uses = new Map<string, number>();
  toks.forEach((tk, k) => {
    if ((tk.kind === "open" || tk.kind === "self") && (matched.has(k) || tk.kind === "self")) uses.set(tk.name!, (uses.get(tk.name!) ?? 0) + 1);
  });
  const nameOk = (nm: string) => XML_VOCAB.has(localName(nm)) || (variant === "uses2" && (uses.get(nm) ?? 0) >= 2);
  toks.forEach((tk, k) => {
    if (tk.kind === "pi") { st.mask.push([tk.lt, tk.gt]); return; }
    if (!(matched.has(k) || tk.kind === "self") || !nameOk(tk.name!)) return;
    let cur = tk.lt;
    for (const [, , vS, vE, an] of tk.attrs) {
      if (an.startsWith("xmlns") || an.endsWith("schemaLocation")) continue;
      st.mask.push([cur, vS]); cur = vE;
    }
    st.mask.push([cur, tk.gt]);
  });
  const stk: string[] = []; let prevEnd = 0;
  toks.forEach((tk, k) => {
    if (tk.lt > prevEnd && stk.length) {
      let role: Role | null = null;
      if (!ISO_FREE.has(localName(stk[stk.length - 1]))) {
        for (let x = stk.length - 1; x >= 0; x--) {
          const ln = localName(stk[x]);
          if (ISO_AGENT.has(ln)) { role = "institution"; break; }
          if (ISO_PARTY.has(ln)) { role = "party"; break; }
        }
      }
      if (role) st.regions.push([prevEnd, tk.lt, role]);
    }
    if (tk.kind === "open" && matched.has(k)) stk.push(tk.name!);
    else if (tk.kind === "close" && matched.has(k)) {
      while (stk.length && stk[stk.length - 1] !== tk.name) stk.pop();
      if (stk.length) stk.pop();
    }
    prevEnd = tk.gt;
  });
}

// ---------------------------------------------------------------- JSON
function scanJson(t: string, st: Structure, variant: string) {
  const s = lstripWS(t);
  if (!s || !"{[".includes(s[0])) return;
  const n = t.length; let i = 0; const ctx: [string, string | null][] = [];
  let pending: string | null = null;
  const keys: [number, number, string][] = []; const strs: [number, number, (string | null)[]][] = [];
  const inObj = () => ctx.length > 0 && ctx[ctx.length - 1][0] === "{";
  while (i < n) {
    const c = t[i];
    if (c === '"') {
      let j = i + 1;
      while (j < n && t[j] !== '"') j += t[j] === "\\" ? 2 : 1;
      if (j >= n) return;
      let k = j + 1;
      while (k < n && WS.includes(t[k])) k++;
      if (k < n && t[k] === ":") { keys.push([i, j + 1, t.slice(i + 1, j)]); pending = t.slice(i + 1, j); i = k + 1; continue; }
      strs.push([i + 1, j, [...ctx.map((x) => x[1]), pending]]); pending = inObj() ? null : pending; i = j + 1; continue;
    }
    if (c === "{" || c === "[") { ctx.push([c, pending]); pending = null; }
    else if (c === "}" || c === "]") { if (ctx.length) ctx.pop(); pending = null; }
    else if (c === ",") { pending = inObj() ? null : pending; }
    else if (digit(c) || c === "-") {
      let j = i;
      while (j < n && (digit(t[j]) || "-+.eE".includes(t[j]))) j++;
      strs.push([i, j, [...ctx.map((x) => x[1]), pending]]); i = j; continue;
    }
    i++;
  }
  if (!keys.length) return;
  st.fmt.push("json");
  const uses = new Map<string, number>();
  for (const [, , k] of keys) uses.set(k, (uses.get(k) ?? 0) + 1);
  for (const [a, b, k] of keys) if (keyInVocab(k) || (variant === "uses2" && uses.get(k)! >= 2)) st.mask.push([a, b]);
  for (const [a, b, path] of strs) {
    const last = path.length ? path[path.length - 1] : null;
    const leaf = last ? snake(last) : "";
    if (ACCOUNT_LEAF.has(leaf)) continue;
    let role: Role | null = null;
    const ps = path.filter((p): p is string => !!p);
    for (let x = ps.length - 1; x >= 0; x--) { const r = keyRole(ps[x]); if (r) { role = r; break; } }
    if (role) st.regions.push([a, b, role]);
  }
}

// ---------------------------------------------------------------- CSV / TSV / pipe tables
function lines(t: string): [number, string][] {
  const out: [number, string][] = []; let pos = 0;
  for (const ln of t.split("\n")) { out.push([pos, ln]); pos += ln.length + 1; }
  return out;
}
function scanCsv(t: string, st: Structure, variant: string, ruleSpans: Range[]) {
  const L = lines(t); let i = 0;
  while (i < L.length) {
    let best: [string, number] | null = null;
    for (const d of [",", "\t", ";", "|"]) {
      const cnt = count(L[i][1], d);
      if (cnt < 2) continue;
      let j = i;
      while (j < L.length && count(L[j][1], d) === cnt) j++;
      if (j - i >= 3) { best = [d, j]; break; }
    }
    if (!best) { i++; continue; }
    const [d, j] = best; st.fmt.push("csv");
    const [hs, hl] = L[i];
    const cells: [number, number, string][] = []; let cur = hs;
    for (const part of hl.split(d)) { cells.push([cur, cur + part.length, part]); cur += part.length + 1; }
    const dataLike = ruleSpans.some(([a, b]) => a < hs + hl.length && hs < b);
    if (!dataLike) {
      for (const [a, b] of cells) {
        let s2 = a, e2 = b;
        while (s2 < e2 && " \"'".includes(t[s2])) s2++;
        while (e2 > s2 && " \"'".includes(t[e2 - 1])) e2--;
        const cell = t.slice(s2, e2);
        if (e2 > s2 && (keyInVocab(cell) || (variant === "uses2" && /^[A-Za-z _/#.()-]+$/.test(cell)))) st.mask.push([s2, e2]);
      }
      const roles = cells.map(([, , part]) => keyRole(stripChars(part, " \"'")));
      for (let r = i + 1; r < j; r++) {
        const [rs, rl] = L[r]; let c2 = rs;
        rl.split(d).forEach((part, ci) => {
          if (ci < roles.length && roles[ci]) st.regions.push([c2, c2 + part.length, roles[ci]!]);
          c2 += part.length + 1;
        });
      }
    }
    i = j;
  }
}

// ---------------------------------------------------------------- SWIFT MT
function scanSwift(t: string, st: Structure) {
  const L = lines(t); const fields: [number, number, string][] = [];
  for (const [pos, ln] of L) { const m = /^:([0-9]{2}[A-Z]?):/.exec(ln); if (m) fields.push([pos, pos + m[0].length, m[1]]); }
  if (!(lstripWS(t).startsWith("{1:") || t.includes("{4:") || fields.length >= 3)) return;
  st.fmt.push("swift");
  for (const m of t.matchAll(/\{[0-9]{1,3}:/g)) st.mask.push([m.index!, m.index! + m[0].length]);
  for (const [pos, ln] of L) if (ln.startsWith("-}")) st.mask.push([pos, pos + 2]);
  for (const m of t.matchAll(/\{([12]):([^{}]*)\}/g)) { const s2 = m.index! + 3; st.regions.push([s2, s2 + m[2].length, "institution"]); }
  fields.forEach(([a, b, tag], k) => {
    st.mask.push([a, b]); const end = k + 1 < fields.length ? fields[k + 1][0] : t.length;
    const num = tag.slice(0, 2); const seg = t.slice(b, end);
    if (num === "50" || num === "59") st.regions.push([b, end, "party"]);
    else if (["51", "52", "53", "54", "55", "56", "57"].includes(num)) st.regions.push([b, end, "institution"]);
    else if (num === "86") {
      for (const m of seg.matchAll(/\?[0-9]{2}/g)) st.mask.push([b + m.index!, b + m.index! + m[0].length]);
      for (const m of seg.matchAll(/\/(ORDP|BENM)\//g)) st.mask.push([b + m.index!, b + m.index! + m[0].length]);
      for (const m of seg.matchAll(/\?(3[0-4])([^?\n]*)/g)) {
        const s2 = b + m.index! + 3; st.regions.push([s2, s2 + m[2].length, m[1] === "30" ? "institution" : "party"]);
      }
      for (const m of seg.matchAll(/\/(ORDP|BENM)\/([^/\n]*)/g)) {
        const s2 = b + m.index! + m[1].length + 2; st.regions.push([s2, s2 + m[2].length, "party"]);
      }
    }
  });
}

// ---------------------------------------------------------------- FIX
function scanFix(t: string, st: Structure) {
  const i = t.indexOf("8=FIX");
  if (i < 0) return;
  st.fmt.push("fix");
  const flds: [number, number, string, number, number][] = []; const n = t.length; let j = i;
  const re = /[0-9]{1,5}=/y;
  while (j < n) {
    re.lastIndex = j; const m = re.exec(t);
    if (!m) { j++; continue; }
    const mEnd = j + m[0].length; let k = mEnd;
    while (k < n && !"\x01|\n".includes(t[k]) && !t.startsWith("^A", k)) k++;
    flds.push([j, mEnd, m[0].slice(0, -1), mEnd, k]); j = k + (t.startsWith("^A", k) ? 2 : 1);
  }
  for (const [a, b] of flds) st.mask.push([a, b]);
  flds.forEach(([, , tag, vs, ve], k) => {
    if (tag !== "448" && tag !== "523") return;
    const rt = tag === "448" ? "452" : "803"; let role: Role | null = null;
    for (const [, , tag2, vs2, ve2] of flds.slice(k + 1)) {
      if (tag2 === tag) break;
      if (tag2 === rt) {
        const code = t.slice(vs2, ve2);
        if (tag === "448") role = FIX_PARTY_452.has(code) ? "party" : FIX_INST_452.has(code) ? "institution" : null;
        else role = FIX_PARTY_803.has(code) ? "party" : FIX_INST_803.has(code) ? "institution" : null;
        break;
      }
    }
    if (role) st.regions.push([vs, ve, role]);
  });
}

// ---------------------------------------------------------------- EDIFACT
function scanEdifact(t: string, st: Structure) {
  const s = lstripWS(t);
  if (!(s.startsWith("UNA") || s.startsWith("UNB+") || s.startsWith("UNH+"))) return;
  st.fmt.push("edifact");
  const n = t.length; let segS = t.indexOf(s.slice(0, 3));
  while (segS < n) {
    let j = segS;
    while (j < n && t[j] !== "'") j += t[j] === "?" ? 2 : 1;
    while (segS < j && WS.includes(t[segS])) segS++;
    const tag = t.slice(segS, segS + 3);
    if (/^[A-Z]{3}$/.test(tag)) {
      st.mask.push([segS, segS + 3]);
      if (EDI_QUAL_SEGS.has(tag) && segS + 3 < j && t[segS + 3] === "+") {
        const qS = segS + 4; let qE = qS;
        while (qE < j && !"+:".includes(t[qE])) qE++;
        const q = t.slice(qS, qE);
        if (qE > qS && /^[A-Z0-9]{1,3}$/.test(q)) st.mask.push([qS, qE]);
        let role: Role | null = null;
        if (tag === "NAD") role = NAD_INST.has(q) ? "institution" : NAD_PARTY.has(q) ? "party" : null;
        else if (tag === "CTA") role = "party";
        if (tag === "FII") {
          const e2s = qE < j && t[qE] === "+" ? qE + 1 : qE; let e2e = e2s;
          while (e2e < j && t[e2e] !== "+") e2e += t[e2e] === "?" ? 2 : 1;
          st.regions.push([e2s, e2e, "party"]); st.regions.push([e2e, j, "institution"]);
        } else if (role) st.regions.push([qE, j, role]);
      }
    }
    segS = j + 1;
  }
}

// ---------------------------------------------------------------- NACHA and W-2 / 1099
function scanNacha(t: string, st: Structure) {
  const ls = t.split("\n");
  // NACHA is ASCII by specification; positional columns are only meaningful (and identical in Python) on ASCII text
  if (!/^[\x00-\x7f]*$/.test(t) || !ls.length || !ls[0].startsWith("101") || ls.filter((l) => "15678 9".includes(l.slice(0, 1))).length < ls.length - 1) return;
  st.fmt.push("nacha"); let pos = 0;
  const reg = (a: number, b: number, r: Role) => { if (b > a) st.regions.push([a, b, r]); };
  for (const l of ls) {
    const rt = l.slice(0, 1);
    if (rt === "1" || rt === "5") reg(pos, pos + l.length, "institution");
    else if (rt === "6") {
      reg(pos + 3, pos + Math.min(l.length, 12), "institution");
      reg(pos + 12, pos + Math.min(l.length, 29), "party");
      reg(pos + 39, pos + Math.min(l.length, 76), "party");
    }
    pos += l.length + 1;
  }
}
function scanTaxForm(t: string, st: Structure) {
  const head = t.slice(0, 200);
  if (!/(\bform[ \t]+1099\b|\b1099-[A-Z]{2,4}\b|\bW-?2\b)/i.test(head)) return;
  st.fmt.push("taxform");
  const marks: [number, Role][] = [];
  for (const m of t.matchAll(/\b(employer|payer|employee|recipient)(?:'s|’s)?\b/gi))
    marks.push([m.index!, ["employer", "payer"].includes(lower(m[1])) ? "institution" : "party"]);
  marks.forEach(([a, role], k) => st.regions.push([a, k + 1 < marks.length ? marks[k + 1][0] : t.length, role]));
}

// ---------------------------------------------------------------- entry point
export function union(rs: Range[]): Range[] {
  const out: Range[] = [];
  for (const [a, b] of rs.filter((r) => r[1] > r[0]).sort((x, y) => x[0] - y[0] || x[1] - y[1])) {
    if (out.length && a <= out[out.length - 1][1]) out[out.length - 1][1] = Math.max(out[out.length - 1][1], b);
    else out.push([a, b]);
  }
  return out;
}
export function analyse(text: string, variant = "vocab", ruleSpans: Range[] = []): Structure {
  const st: Structure = { fmt: [], mask: [], regions: [] };
  scanXml(text, st, variant); scanJson(text, st, variant);
  scanSwift(text, st); scanFix(text, st); scanEdifact(text, st); scanNacha(text, st);
  if (!st.fmt.length) scanCsv(text, st, variant, ruleSpans);
  scanTaxForm(text, st);
  st.mask = union(st.mask);
  return st;
}
/** Disjoint segments -> role of the innermost region there: the shortest region containing the point, the
 *  earliest-listed one on equal length. Sweep with a binary heap, O(r log r). Mirrors redactd/structure.py _role_index(). */
function roleIndex(regions: Region[]): [number[], (Role | null)[]] {
  const order = regions.map((_, i) => i).sort((x, y) => regions[x][0] - regions[y][0] || x - y);
  const pts = [...new Set(regions.flatMap(([s, e]) => [s, e]))].sort((x, y) => x - y);
  const heap: number[] = [];   // region indices, ordered by (length, index)
  const less = (x: number, y: number) => {
    const lx = regions[x][1] - regions[x][0], ly = regions[y][1] - regions[y][0];
    return lx < ly || (lx === ly && x < y);
  };
  const push = (v: number) => {
    heap.push(v); let i = heap.length - 1;
    while (i > 0) { const p = (i - 1) >> 1; if (!less(heap[i], heap[p])) break; [heap[i], heap[p]] = [heap[p], heap[i]]; i = p; }
  };
  const pop = () => {
    const last = heap.pop()!;
    if (!heap.length) return;
    heap[0] = last; let i = 0;
    while (true) {
      const l = 2 * i + 1, r = l + 1; let m = i;
      if (l < heap.length && less(heap[l], heap[m])) m = l;
      if (r < heap.length && less(heap[r], heap[m])) m = r;
      if (m === i) break;
      [heap[i], heap[m]] = [heap[m], heap[i]]; i = m;
    }
  };
  const segStart: number[] = [], segRole: (Role | null)[] = []; let j = 0;
  for (const p of pts) {
    while (j < order.length && regions[order[j]][0] <= p) push(order[j++]);
    while (heap.length && regions[heap[0]][1] <= p) pop();
    segStart.push(p); segRole.push(heap.length ? regions[heap[0]][2] : null);
  }
  return [segStart, segRole];
}
const ROLE_INDEX = new WeakMap<Region[], { n: number; idx: [number[], (Role | null)[]] }>();
/** Role of the innermost (shortest) region that contains the span's midpoint; "unknown" if none. */
export function roleAt(st: Structure, a: number, b: number): Role | "unknown" {
  if (!st.regions.length) return "unknown";
  let c = ROLE_INDEX.get(st.regions);
  if (!c || c.n !== st.regions.length) { c = { n: st.regions.length, idx: roleIndex(st.regions) }; ROLE_INDEX.set(st.regions, c); }
  const [segStart, segRole] = c.idx; const mid = Math.floor((a + b) / 2);
  let lo = 0, hi = segStart.length;
  while (lo < hi) { const m = (lo + hi) >> 1; if (segStart[m] <= mid) lo = m + 1; else hi = m; }
  return (lo > 0 ? segRole[lo - 1] : null) ?? "unknown";
}

// ---------------------------------------------------------------- field typing (H4b, research/experiments/EXP-004.md)
// Values typed by their specification-defined position: Nacha Operating Rules record layouts; UN/EDIFACT NAD / FII / CTA.
// redact.ts finalize adds them as rule-backed findings. Mirrors redactd/structure.py field_spans().
export const FIELD_WHY = "typed by its field position";
export type FieldSpan = [number, number, "NAME" | "ORG" | "ADDRESS", string];

function ftrim(t: string, a: number, b: number): [number, number] {
  while (a < b && " \t\r".includes(t[a])) a++;
  while (b > a && " \t\r".includes(t[b - 1])) b--;
  return [a, b];
}
function femit(out: FieldSpan[], t: string, a0: number, b0: number, typ: FieldSpan[2], label: string) {
  const [a, b] = ftrim(t, a0, b0);
  if (b > a && [...t.slice(a, b)].some(alpha)) out.push([a, b, typ, label]);
}

const NACHA_CORPORATE_SEC = new Set(["CCD", "CTX"]);
function fieldsNacha(t: string, out: FieldSpan[]) {
  const ls = t.split("\n");
  if (!/^[\x00-\x7f]*$/.test(t) || !ls.length || !ls[0].startsWith("101") || ls.filter((l) => "15678 9".includes(l.slice(0, 1))).length < ls.length - 1) return;
  let pos = 0, sec = "";
  for (const l of ls) {
    const n = l.length, rt = l.slice(0, 1);
    if (rt === "1") {
      femit(out, t, pos + 40, pos + Math.min(n, 63), "ORG", "nacha_destination_name");
      femit(out, t, pos + 63, pos + Math.min(n, 86), "ORG", "nacha_origin_name");
    } else if (rt === "5") {
      femit(out, t, pos + 4, pos + Math.min(n, 20), "ORG", "nacha_company_name");
      sec = l.slice(50, 53);
    } else if (rt === "6") {
      femit(out, t, pos + 54, pos + Math.min(n, 76), NACHA_CORPORATE_SEC.has(sec) ? "ORG" : "NAME", "nacha_individual_name");
    }
    pos += n + 1;
  }
}

/** [start, end) pieces split on an unescaped separator (EDIFACT release character "?"). */
function fsplit(t: string, a: number, b: number, sep: string): [number, number][] {
  const out: [number, number][] = []; let i = a, s = a;
  while (i < b) {
    const c = t[i];
    if (c === "?") { i += 2; continue; }
    if (c === sep) { out.push([s, i]); s = i + 1; }
    i++;
  }
  out.push([s, Math.min(i, b)]);
  return out;
}
function fsegments(t: string): [number, number][] {
  const out: [number, number][] = []; const n = t.length; let i = 0, s = 0;
  while (i < n) {
    const c = t[i];
    if (c === "?") { i += 2; continue; }
    if (c === "'") { out.push([s, i]); s = i + 1; }
    i++;
  }
  if (s < n) out.push([s, n]);
  return out;
}
const NAD_ELEMENTS: [number, FieldSpan[2], string][] = [[4, "NAME", "edi_nad_party_name"], [5, "ADDRESS", "edi_nad_street"],
  [6, "ADDRESS", "edi_nad_city"], [7, "ADDRESS", "edi_nad_subdivision"], [8, "ADDRESS", "edi_nad_postcode"]];
function fieldsEdifact(t: string, out: FieldSpan[]) {
  const s = lstripWS(t);
  if (!(s.startsWith("UNA") || s.startsWith("UNB+") || s.startsWith("UNH+"))) return;
  for (const [a0, b] of fsegments(t)) {
    let [a] = ftrim(t, a0, b);
    while (a < b && t[a] === "\n") a++;
    const tag = t.slice(a, a + 3);
    if (tag !== "NAD" && tag !== "FII" && tag !== "CTA") continue;
    const els = fsplit(t, a, b, "+");
    if (tag === "NAD") {
      for (const [k, typ, lab] of NAD_ELEMENTS) if (k < els.length) for (const [ca, cb] of fsplit(t, els[k][0], els[k][1], ":")) femit(out, t, ca, cb, typ, lab);
    } else if (tag === "FII") {
      if (els.length > 2) {
        const c = fsplit(t, els[2][0], els[2][1], ":");
        if (c.length > 1) femit(out, t, c[1][0], c[1][1], "NAME", "edi_fii_account_holder");
        if (c.length > 2) femit(out, t, c[2][0], c[2][1], "NAME", "edi_fii_account_holder");
      }
      if (els.length > 3) {
        const c = fsplit(t, els[3][0], els[3][1], ":");
        if (c.length > 6) femit(out, t, c[6][0], c[6][1], "ORG", "edi_fii_institution_name");
        if (c.length > 7) femit(out, t, c[7][0], c[7][1], "ADDRESS", "edi_fii_branch_place");
      }
    } else if (tag === "CTA" && els.length > 2) {
      const c = fsplit(t, els[2][0], els[2][1], ":");
      if (c.length > 1) femit(out, t, c[1][0], c[1][1], "NAME", "edi_cta_contact_name");
    }
  }
}

export function fieldSpans(text: string): FieldSpan[] {
  const out: FieldSpan[] = [];
  fieldsNacha(text, out); fieldsEdifact(text, out);
  return out;
}
