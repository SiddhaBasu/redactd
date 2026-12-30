"use client";
// Bulk redaction: add many files -> scan them one at a time -> decide once per value -> download a zip.
// Scanning uses the same detectors and policy as the Redact page; lib/bulk.ts makes the results consistent.
import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { PageHeader } from "../../components/Site";
import { Progress, Segmented, Switch } from "../../components/ui";
import { detectOnServer, extractOnServer } from "../../lib/api";
import { batchReport, buildBatch, MAX_BATCH_CHARS, MAX_FILE_BYTES, MAX_FILES, outputNames, renderBatch, type ScannedDoc } from "../../lib/bulk";
import { count } from "../../lib/analytics";
import { TYPE_INFO } from "../../lib/labels";
import { readPdf, redactPdf, type PdfDoc } from "../../lib/pdf";
import { DEFAULT_POLICY, loadPolicy, optionsFor, presetById, styleFor, type UserPolicy } from "../../lib/presets";
import { finalize } from "../../lib/redact";
import type { DetectMode, Span, WorkerResponse } from "../../lib/types";
import { passwordStrength, sealVault } from "../../lib/vault";
import { zip } from "../../lib/zip";

type Where = "device" | "server";
interface Item { key: number; file: File; status: "queued" | "working" | "done" | "error"; note: string; doc?: ScannedDoc; pdf?: PdfDoc }
const BINARY = /\.(docx|msg)$/i, PDF = /\.pdf$/i, EMAIL = /\.eml$/i, SHOWN = 300;

function download(name: string, data: BlobPart, type: string) {
  const url = URL.createObjectURL(new Blob([data], { type }));
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

/** The free server allows a set number of requests a minute: wait and try again rather than fail the file. */
async function paced<T>(f: () => Promise<T>, signal: AbortSignal, waiting: () => void): Promise<T> {
  for (let tries = 0; ; tries++) {
    try { return await f(); }
    catch (e) {
      if (tries >= 4 || !(e as Error).message.startsWith("Too many requests")) throw e;
      waiting();
      await new Promise<void>((ok, no) => {
        const t = setTimeout(ok, 20_000);
        signal.addEventListener("abort", () => { clearTimeout(t); no(new DOMException("aborted", "AbortError")); }, { once: true });
      });
    }
  }
}

export default function BulkPage() {
  const [items, setItems] = useState<Item[]>([]);
  const [where, setWhere] = useState<Where>("device");
  const [mode, setMode] = useState<DetectMode>("standard");
  const [policy, setPolicy] = useState<UserPolicy>(DEFAULT_POLICY);
  const [busy, setBusy] = useState(false);
  const [status, setStatus] = useState<{ stage: string; pct: number } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [kept, setKept] = useState<Set<string>>(new Set());
  const [terms, setTerms] = useState<string[]>([]);
  const [term, setTerm] = useState("");
  const [filter, setFilter] = useState("");
  const [onlyUnsure, setOnlyUnsure] = useState(false);
  const [numbered, setNumbered] = useState(true);
  const [password, setPassword] = useState("");
  const [dragging, setDragging] = useState(false);
  const [building, setBuilding] = useState("");     // progress while PDFs are redrawn for the zip
  const worker = useRef<Worker | null>(null), abort = useRef<AbortController | null>(null), nextKey = useRef(1);

  useEffect(() => { count("visit_bulk"); setPolicy(loadPolicy()); return () => { abort.current?.abort(); worker.current?.terminate(); }; }, []);

  function add(list: FileList | File[]) {
    const files = Array.from(list);
    setError(items.length + files.length > MAX_FILES ? `A batch holds up to ${MAX_FILES} files. The rest were not added.` : null);
    setItems((cur) => [...cur, ...files.slice(0, Math.max(0, MAX_FILES - cur.length)).map((file): Item => ({ key: nextKey.current++, file, status: "queued", note: "" }))]);
  }
  const patch = (key: number, p: Partial<Item>) => setItems((cur) => cur.map((i) => (i.key === key ? { ...i, ...p } : i)));
  const reset = () => { setItems([]); setKept(new Set()); setTerms([]); setError(null); setPassword(""); };

  function onDevice(text: string, o: ReturnType<typeof optionsFor>, signal: AbortSignal, progress: (s: string) => void): Promise<Span[]> {
    worker.current ??= new Worker(new URL("../../workers/detect.worker.ts", import.meta.url), { type: "module" });
    const w = worker.current;
    return new Promise((resolve, reject) => {
      const stop = () => { w.terminate(); worker.current = null; reject(new DOMException("aborted", "AbortError")); };
      signal.addEventListener("abort", stop, { once: true });
      const end = () => signal.removeEventListener("abort", stop);
      w.onmessage = (e: MessageEvent<WorkerResponse>) => {
        const m = e.data;
        if (m.kind === "progress") progress(m.stage);
        else if (m.kind === "error") { end(); reject(new Error(`On-device detection failed: ${m.message}`)); }
        else { end(); resolve(m.spans); }
      };
      w.onerror = () => { end(); worker.current = null; reject(new Error("On-device detection could not start in this browser.")); };
      w.postMessage({ kind: "detect", text, mode, sensitivity: o.sensitivity, domain: policy.domain });
    });
  }

  async function read(f: File, signal: AbortSignal, waiting: () => void): Promise<{ text: string; pdf?: PdfDoc }> {
    if (PDF.test(f.name)) {      // read in the browser, so it works on this device too
      const pdf = await readPdf(new Uint8Array(await f.arrayBuffer()));
      if (pdf.text.length > MAX_FILE_BYTES) throw new Error("The text is larger than 1 MB");
      return { text: pdf.text, pdf };
    }
    if (BINARY.test(f.name) || (EMAIL.test(f.name) && where === "server")) {
      if (where !== "server") throw new Error("Needs the server to convert it to text");
      if (f.size > 10_000_000) throw new Error("Larger than 10 MB");
      const r = await paced(() => extractOnServer(f, false, signal), signal, waiting);
      if (r.text.length > MAX_FILE_BYTES) throw new Error("The text is larger than 1 MB");
      return { text: r.text };
    }
    if (f.size > MAX_FILE_BYTES) throw new Error("Larger than 1 MB");
    const t = await f.text();
    if (t.slice(0, 4000).includes(String.fromCharCode(0))) throw new Error("Not a text file");
    return { text: t };
  }

  async function run() {
    const ctl = (abort.current = new AbortController()), o = optionsFor(policy);
    setBusy(true); setError(null);
    const todo = items.filter((i) => i.status !== "done");
    let chars = items.reduce((a, i) => a + (i.doc?.text.length ?? 0), 0);
    for (const [n, item] of todo.entries()) {
      const pct = (100 * n) / todo.length, label = `File ${n + 1} of ${todo.length}`;
      const say = (s: string) => setStatus({ stage: `${label}: ${s}`, pct });
      patch(item.key, { status: "working", note: "" }); say("reading");
      try {
        const waiting = () => say("waiting for the server's per-minute limit");
        const { text, pdf } = await read(item.file, ctl.signal, waiting);
        if (pdf && !text) throw new Error("A scan: redact it on the Redact page");
        if (chars + text.length > MAX_BATCH_CHARS) throw new Error("The batch is over 20 MB of text");
        say("scanning");
        const raw = where === "device"
          ? await onDevice(text, o, ctl.signal, say)
          : (await paced(() => detectOnServer(text, mode, o, (s) => say(s), ctl.signal, policy.domain), ctl.signal, waiting)).spans;
        chars += text.length;
        patch(item.key, { status: "done", pdf, doc: { id: item.key, name: item.file.name, text, spans: finalize(text, raw, o) } });
      } catch (e) {
        if (ctl.signal.aborted) { patch(item.key, { status: "queued" }); break; }
        const message = e instanceof TypeError ? "Could not reach the server" : (e as Error).message;
        patch(item.key, { status: "error", note: message });
        if (/today|tomorrow/.test(message)) { setError(message); break; }     // daily limit: the rest would fail too
      }
    }
    setStatus(null); setBusy(false);
    if (!ctl.signal.aborted) count("bulk_scan");
  }

  // ---- results
  const docs = useMemo(() => items.flatMap((i) => (i.doc ? [i.doc] : [])), [items]);
  const batch = useMemo(() => (!busy && docs.length ? buildBatch(docs, terms) : null), [busy, docs, terms]);
  const style = styleFor(policy);
  const result = useMemo(() => (batch ? renderBatch(batch, kept, style) : null), [batch, kept, style]);
  const failed = items.filter((i) => i.status === "error").map((i) => ({ name: i.file.name, reason: i.note }));
  const shownNames = useMemo(() => outputNames(items.map((i) => i.file.name), numbered), [items, numbered]);
  const nameOf = (id: number) => shownNames[items.findIndex((i) => i.key === id)];
  const clean = result?.outputs.filter((o) => !o.leaks.length) ?? [];
  const unsureIn = (id: number) => !!batch && batch.docs.find((d) => d.id === id)!.spans.some((s) => s.source !== "batch" && (s.score ?? 1) < 0.7 && !(s.sources ?? []).includes("rules"));
  const values = useMemo(() => {
    const q = filter.trim().toLowerCase();
    return (batch?.values ?? []).filter((v) => (!onlyUnsure || v.unsure) && (!q || v.value.toLowerCase().includes(q)));
  }, [batch, filter, onlyUnsure]);
  const toggle = (value: string) => setKept((cur) => { const s = new Set(cur); if (!s.delete(value)) s.add(value); return s; });
  const addTerm = () => { const t = term.trim(); if (t.length >= 2) { setTerms((c) => [...c, t]); setTerm(""); } };

  async function downloadZip() {
    setError(null);
    const names = result!.outputs.map((o) => nameOf(o.id));
    const report = batchReport({ outputs: result!.outputs, names, failed: items.flatMap((i, n) => (i.status === "error" ? [{ name: numbered ? `File ${n + 1}` : i.file.name, reason: i.note }] : [])), values: batch!.values, kept, date: new Date() });
    try {
      const files: { name: string; text: string | Uint8Array }[] = [];
      for (const [n, o] of clean.entries()) {
        const pdf = items.find((i) => i.key === o.id)?.pdf;
        setBuilding(`File ${n + 1} of ${clean.length}`);
        files.push({ name: nameOf(o.id), text: pdf ? await redactPdf(pdf, o.boxes) : o.output });
      }
      download("redacted.zip", zip([...files, { name: "report.md", text: report }]) as BlobPart, "application/zip");
      count("zip_download");
    } catch (e) { setError((e as Error).message); }
    finally { setBuilding(""); }
  }
  async function downloadKey() {
    download("batch.redactd-key.json", JSON.stringify(await sealVault(result!.vault, password), null, 2), "application/json");
  }

  const pending = items.some((i) => i.status !== "done");
  return (
    <>
      <PageHeader eyebrow="Workspace" title="Bulk redaction">Redact up to {MAX_FILES} files together. The same value gets the same placeholder in every file, and you decide about it once. Free while in beta.</PageHeader>
      <div className="container-x py-6"><div className="mx-auto max-w-4xl space-y-5">
        <section className="card space-y-4 p-4 sm:p-5" aria-label="Files and settings"
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)}
          onDrop={(e) => { e.preventDefault(); setDragging(false); if (!busy) add(e.dataTransfer.files); }}
          style={dragging ? { borderColor: "var(--accent)", background: "var(--accent-soft)" } : undefined}>
          <div className="flex flex-wrap items-center gap-3">
            <label className="btn cursor-pointer">Choose files<input type="file" multiple className="sr-only" disabled={busy} data-testid="bulk-files" onChange={(e) => { if (e.target.files) add(e.target.files); e.target.value = ""; }} /></label>
            <span className="text-sm muted">or drop them here. Each up to 1 MB of text.</span>
            {items.length > 0 && !busy && <button type="button" className="btn btn-ghost btn-sm ml-auto" onClick={reset}>Start over</button>}
          </div>
          <div className="flex flex-wrap items-start gap-x-8 gap-y-3 text-sm">
            <div className="space-y-1"><p className="font-semibold">Runs on</p>
              <Segmented label="Where to process" value={where} onChange={(v) => !busy && setWhere(v)} options={[{ id: "device", label: "This device" }, { id: "server", label: "Our server" }]} />
              <p className="max-w-xs text-xs muted">{where === "device" ? "Files never leave this tab. The model downloads once. Word and Outlook files need the server." : "In memory, never stored or logged. Daily limits apply."}</p>
            </div>
            <div className="space-y-1"><p className="font-semibold">Detection</p>
              <Segmented label="Detection mode" value={mode} onChange={(v) => !busy && setMode(v)} options={[{ id: "rules", label: "Fast" }, { id: "standard", label: "Standard" }, { id: "thorough", label: "Thorough" }]} />
            </div>
            <p className="max-w-xs text-xs muted">Uses your preset ({presetById(policy.presetId).name}) and custom terms from the <Link className="link" href="/redact">Redact page</Link>.</p>
          </div>
          {error && <p className="alert alert-danger" role="alert">{error}</p>}
          {items.length > 0 && (
            <ul className="divide-y text-sm" style={{ borderColor: "var(--border)" }} aria-label="Files">
              {items.map((i) => {
                const out = result?.outputs.find((o) => o.id === i.key);
                return (
                  <li key={i.key} className="border-t py-2" style={{ borderColor: "var(--border)" }}>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="mono min-w-0 flex-1 truncate">{i.file.name}</span>
                      {i.status === "error" ? <span className="badge badge-danger">{i.note}</span>
                        : out ? (out.leaks.length ? <span className="badge badge-danger">Held back: a value is still readable</span>
                          : <><span className="muted">{out.redacted} redacted</span>{unsureIn(i.key) && <span className="badge">Check: unsure findings</span>}</>)
                        : <span className="muted">{i.status === "working" ? "Scanning…" : i.status === "done" ? "Scanned" : "Waiting"}</span>}
                      {!busy && <button type="button" className="btn btn-ghost btn-sm" aria-label={`Remove ${i.file.name}`} onClick={() => setItems((c) => c.filter((x) => x.key !== i.key))}>Remove</button>}
                    </div>
                    {out && <details><summary className="link cursor-pointer text-xs">Preview output</summary><pre className="mono mt-1 max-h-64 overflow-auto whitespace-pre-wrap text-xs" data-testid="bulk-output">{out.output.slice(0, 20_000)}</pre>{out.output.length > 20_000 && <p className="text-xs muted">Preview cut at 20,000 characters.</p>}</details>}
                  </li>
                );
              })}
            </ul>
          )}
          {status && <Progress {...status} />}
          <div className="flex gap-2">
            <button type="button" className="btn btn-primary" disabled={!pending || busy} onClick={run}>{busy ? "Scanning…" : `Scan ${items.filter((i) => i.status !== "done").length || ""} files`}</button>
            {busy && <button type="button" className="btn" onClick={() => abort.current?.abort()}>Cancel</button>}
          </div>
        </section>

        {batch && result && (
          <>
            <section className="card space-y-3 p-4 sm:p-5" aria-labelledby="h-values">
              <h2 id="h-values" className="font-semibold">Review: {batch.values.length} different values</h2>
              <p className="text-sm muted">Untick a value to keep it visible in every file.</p>
              <div className="flex flex-wrap items-center gap-3">
                <input className="input w-full sm:w-60" aria-label="Filter values" placeholder="Filter values" value={filter} onChange={(e) => setFilter(e.target.value)} />
                <Switch label="Only unsure" checked={onlyUnsure} onChange={setOnlyUnsure} />
              </div>
              <ul className="max-h-96 overflow-auto text-sm">
                {values.slice(0, SHOWN).map((v) => (
                  <li key={v.value}><label className="flex items-center gap-2 py-1">
                    <input type="checkbox" checked={!kept.has(v.value)} onChange={() => toggle(v.value)} />
                    <span className="badge">{TYPE_INFO[v.type].short}</span>
                    <span className="mono min-w-0 flex-1 truncate">{v.value}</span>
                    <span className="muted whitespace-nowrap text-xs">{v.count}× in {v.files} file{v.files === 1 ? "" : "s"}{v.unsure ? " · unsure" : ""}</span>
                  </label></li>
                ))}
              </ul>
              {values.length > SHOWN && <p className="text-xs muted">Showing {SHOWN} of {values.length}. Filter to see the rest.</p>}
              <div className="flex flex-wrap items-center gap-2">
                <input className="input w-full sm:w-72" aria-label="Also redact this text" placeholder="Something missed? Type it" value={term} onChange={(e) => setTerm(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter") addTerm(); }} />
                <button type="button" className="btn" onClick={addTerm} disabled={term.trim().length < 2}>Redact in all files</button>
                {terms.map((t, n) => <button key={t + n} type="button" className="badge" aria-label={`Stop redacting ${t}`} onClick={() => setTerms((c) => c.filter((_, k) => k !== n))}>{t} ×</button>)}
              </div>
            </section>

            <section className="card space-y-4 p-4 sm:p-5" aria-labelledby="h-export">
              <h2 id="h-export" className="font-semibold">Download</h2>
              <p className="text-sm muted">Automatic detection misses things. Preview the files before you share them. PDFs come back as PDFs made of page pictures; text inside pictures in a PDF is not found. Word and Outlook files come back as text.</p>
              <Switch label="Number the file names (original names can contain personal details)" checked={numbered} onChange={setNumbered} />
              {failed.length > 0 && <p className="alert alert-warn text-sm">{failed.length} file{failed.length === 1 ? " was" : "s were"} not processed and will not be in the zip.</p>}
              <button type="button" className="btn btn-primary" disabled={!clean.length || !!building} onClick={downloadZip}>{building || `Download zip (${clean.length} file${clean.length === 1 ? "" : "s"})`}</button>
              {style === "placeholder" && Object.keys(result.vault).length > 0 && (
                <div className="space-y-2 border-t pt-3" style={{ borderColor: "var(--border)" }}>
                  <label htmlFor="bulk-pw" className="text-sm font-semibold">Restore key (optional)</label>
                  <p className="text-xs muted">One key restores every file. It downloads separately: do not send it with the zip. A lost key or password cannot be recovered.</p>
                  <div className="flex flex-wrap items-center gap-2">
                    <input id="bulk-pw" type="password" className="input w-full sm:w-72" autoComplete="new-password" placeholder="Password, at least 8 characters" value={password} onChange={(e) => setPassword(e.target.value)} />
                    <button type="button" className="btn" disabled={password.length < 8} onClick={downloadKey}>Download restore key</button>
                    {password && <span className="text-xs muted">{passwordStrength(password).label}</span>}
                  </div>
                </div>
              )}
            </section>
          </>
        )}
      </div></div>
    </>
  );
}
