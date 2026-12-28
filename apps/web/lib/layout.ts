// Row layout for the virtualised document viewer. The document is soft-wrapped into fixed-height rows at a known
// width (columns of a monospace font, or pixels measured for a proportional one), so every row has the same height (cheap virtualisation of a 1 MB
// file) and every character keeps an exact [start, end) offset (findings never drift).
export interface Rows { start: Int32Array; end: Int32Array; count: number; cols: number }

const isWide = (code: number) =>
  (code >= 0x1100 && code <= 0x115f) || (code >= 0x2e80 && code <= 0xa4cf) || (code >= 0xac00 && code <= 0xd7a3) ||
  (code >= 0xf900 && code <= 0xfaff) || (code >= 0xfe30 && code <= 0xfe4f) || (code >= 0xff00 && code <= 0xff60) || (code >= 0xffe0 && code <= 0xffe6);

/** For a proportional font: the width of one code point, and extra width needed at an offset (a replacement that is
 *  wider than the value it replaces). `cols` is then a width in pixels. */
export interface Metrics { advance: (codePoint: number) => number; extra?: (offset: number) => number }

/** Looks like columns that must stay aligned (CSV, fixed-width records, tables, markup), so use a monospace font. */
export function isColumnar(text: string, name = ""): boolean {
  if (/\.(csv|tsv|json|jsonl|xml|ya?ml|log|html)$/i.test(name)) return true;
  const lines = text.slice(0, 20_000).split("\n").map((l) => l.replace(/\r$/, "")).filter((l) => l.trim()).slice(0, 200);
  if (!lines.length) return false;
  if (/^\s*[<{[]/.test(lines[0]) || /^(UNA|UNB|ISA|8=FIX)/.test(lines[0])) return true;
  const share = (f: (l: string) => boolean) => lines.filter(f).length / lines.length;
  if (lines.length >= 2 && share((l) => /\S(\t| {3,})\S|\|.*\|/.test(l)) >= 0.3) return true;
  const sameAs = (n: (l: string) => number) => { const first = n(lines[0]); return share((l) => n(l) === first) >= 0.8 ? first : 0; };
  if (lines.length >= 3 && sameAs((l) => l.split(",").length - 1) >= 2) return true;
  return lines.length >= 2 && sameAs((l) => l.length) >= 72;
}

/** Split `text` into rows of at most `cols` columns, breaking after spaces where possible. Rows cover every
 *  character except the newline that ends a line; a row never splits a surrogate pair. */
export function wrapRows(text: string, cols: number, m?: Metrics): Rows {
  cols = Math.max(8, Math.floor(cols));
  let cap = Math.max(16, Math.ceil(text.length / 40)), n = 0;
  let start = new Int32Array(cap), end = new Int32Array(cap);
  const push = (a: number, b: number) => {
    if (n === cap) { cap *= 2; const s2 = new Int32Array(cap), e2 = new Int32Array(cap); s2.set(start); e2.set(end); start = s2; end = e2; }
    start[n] = a; end[n] = b; n++;
  };
  let ls = 0;
  const L = text.length;
  while (ls <= L) {
    let le = text.indexOf("\n", ls);
    if (le < 0) le = L;
    const lineEnd = le > ls && text.charCodeAt(le - 1) === 13 ? le - 1 : le;   // hide \r of \r\n
    if (!m && lineEnd - ls <= cols && !/[^\x00-ჿ]/.test(text.slice(ls, lineEnd))) push(ls, lineEnd);
    else {
      let pos = ls;
      for (;;) {
        // advance up to `cols` columns
        let i = pos, w = 0, lastSpace = -1;
        while (i < lineEnd) {
          const c = text.charCodeAt(i);
          const pair = c >= 0xd800 && c <= 0xdbff && i + 1 < lineEnd;
          const cw = m ? m.advance(pair ? text.codePointAt(i)! : c) + (m.extra?.(i) ?? 0) : pair || isWide(c) ? 2 : 1;
          if (w + cw > cols && i > pos) break;
          w += cw; i += pair ? 2 : 1;
          if (c === 32 || c === 9) lastSpace = i;
        }
        if (i >= lineEnd) { push(pos, lineEnd); break; }
        const cut = lastSpace > pos ? lastSpace : Math.max(i, pos + 1);
        push(pos, cut); pos = cut;
      }
    }
    if (le >= L) break;
    ls = le + 1;
  }
  return { start: start.subarray(0, n), end: end.subarray(0, n), count: n, cols };
}

/** Index of the row containing `offset` (the last row whose start <= offset). */
export function rowAt(rows: Rows, offset: number): number {
  let lo = 0, hi = rows.count - 1;
  while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (rows.start[mid] <= offset) lo = mid; else hi = mid - 1; }
  return lo;
}

/** Index of the first span (sorted, non-overlapping) whose end is after `offset`. */
export function firstSpanAfter(spans: { start: number; end: number }[], offset: number): number {
  let lo = 0, hi = spans.length;
  while (lo < hi) { const mid = (lo + hi) >> 1; if (spans[mid].end <= offset) lo = mid + 1; else hi = mid; }
  return lo;
}
