"use client";
// The workspace: add a document -> scan -> review every finding -> export a redacted copy (+ optional restore key).
// Detection returns raw findings (from the API or the on-device worker); the policy is always applied here in the
// browser by lib/redact.ts finalize(), so presets, custom terms and the allow-list never leave the device and can
// be changed after a scan without sending the document again.
import { useCallback, useEffect, useMemo, useReducer, useRef, useState, type ReactNode, type RefObject } from "react";
import { DOMAINS, TYPE_INFO, TYPES } from "../../lib/labels";
import { finalize, leakCheck, render, replacementsFor, restore } from "../../lib/redact";
import { sealVault, passwordStrength } from "../../lib/vault";
import { readPdf, redactPages, viewBoxes, type Box, type PdfDoc } from "../../lib/pdf";
import { readPictures, stillReadable } from "../../lib/ocr";
import { PagePreview } from "../../components/PagePreview";
import { count } from "../../lib/analytics";
import { detectOnServer, extractOnServer, serverHealth } from "../../lib/api";
import { DEFAULT_POLICY, loadPolicy, optionsFor, presetById, savePolicy, styleFor, type UserPolicy } from "../../lib/presets";
import { personWarnings, some, type Found } from "../../lib/graph";
import { identifying } from "../../lib/identify";
import { approvedKeys, countsByType, doubtfulValues, emptyReview, rejectedKeys, reviewReducer, searchSpans, valueOf } from "../../lib/review";
import { baseName, buildReport, redactedName, reportMarkdown, sha256 } from "../../lib/report";
import { EXAMPLES, SAMPLE_NAME, SAMPLE_TEXT } from "../../lib/sample";
import { RULES_VERSION } from "../../lib/rules";
import { hasModel, modelMegabytes } from "../../lib/models";
import type { DetectMode, OutputStyle, PiiType, ReviewSpan, Span, WorkerResponse } from "../../lib/types";
import { PeekText } from "../../components/Peek";
import { Viewer, type ViewerHandle } from "../../components/Viewer";
import { Sidebar } from "../../components/Sidebar";
import type { Where } from "../../components/DataPanel";
import { ShortcutOverlay } from "../../components/Shortcuts";
import { isColumnar } from "../../lib/layout";
import { Progress, Segmented, Switch } from "../../components/ui";
import { choosePreset, DOMAIN_IDS, PRESETS, parseTerms, STRICTNESS, strictnessById } from "../../lib/presets";

const MAX_BYTES = 1_000_000;
const NO_SPANS: ReviewSpan[] = [];
const MODES: { id: DetectMode; name: string; note: string }[] = [
  { id: "rules", name: "Fast", note: "Pattern rules with checksums. Structured identifiers only." },
  { id: "standard", name: "Standard", note: "Rules plus a compact model: names, places, context." },
  { id: "thorough", name: "Thorough", note: "Adds a second model for the best recall. Recommended." },
];
const BINARY = /\.(docx|msg)$/i, PDF = /\.pdf$/i, PICTURE = /\.(png|jpe?g|webp)$/i, EMAIL = /\.eml$/i;

function download(name: string, data: string | Uint8Array<ArrayBuffer>, type = "text/plain;charset=utf-8") {
  const url = URL.createObjectURL(new Blob([data], { type }));
  const a = Object.assign(document.createElement("a"), { href: url, download: name });
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
const typing = (t: EventTarget | null) => t instanceof HTMLElement && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));

export default function RedactPage() {
  // ---- document + settings
  const [text, setText] = useState("");
  const [fileName, setFileName] = useState("document.txt");
  const [mode, setMode] = useState<DetectMode>("standard");   // Standard meets the latency target; Thorough is opt-in
  const [showMore, setShowMore] = useState(false), [loaded, setLoaded] = useState(false);
  const [tab, setTab] = useState<"settings" | "text" | "findings">("text");   // which panel narrow screens show
  const [where, setWhere] = useState<Where>("server");
  const [policy, setPolicyState] = useState<UserPolicy>(DEFAULT_POLICY);
  const [serverUp, setServerUp] = useState<boolean | null>(null);
  const [online, setOnline] = useState(true);
  const [dragging, setDragging] = useState(false);
  const [attach, setAttach] = useState<{ file: File; count: number } | null>(null);
  // ---- scan
  const [progress, setProgress] = useState<{ stage: string; pct: number } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [scan, setScan] = useState<{ raw: Span[]; ms: number; versions: Record<string, string>; where: Where; mode: DetectMode; domain: string } | null>(null);
  const abort = useRef<AbortController | null>(null);
  const worker = useRef<Worker | null>(null);
  // ---- review
  const [review, dispatch] = useReducer(reviewReducer, emptyReview);
  const [hidden, setHidden] = useState<Set<PiiType>>(new Set());
  const [dimSure, setDimSure] = useState(false);
  const [dismissed, setDismissed] = useState<Set<string>>(new Set());
  const [peek, setPeek] = useState(true);             // hovering a placeholder shows the original
  const [termsVersion, setTermsVersion] = useState(0);   // remounts the term boxes after a button changed them
  const [view, setView] = useState<"review" | "diff" | "output" | "pages">("review");
  const [editing, setEditing] = useState(false);      // after a scan the input collapses to one line until "Edit text"
  const [addType, setAddType] = useState<PiiType>("NAME");
  const [search, setSearch] = useState<string | null>(null);
  const [help, setHelp] = useState(false);
  const [listOpen, setListOpen] = useState(false);    // the findings list beside the document (wide screens)
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [colors, setColors] = useState(false);       // one highlight colour unless the user asks for colour by type
  const [announce, setAnnounce] = useState("");
  // ---- output
  const [styleOverride, setStyleOverride] = useState<OutputStyle | null>(null);
  const [password, setPassword] = useState("");
  const [leaks, setLeaks] = useState<string[] | null>([]);
  const [pdf, setPdf] = useState<PdfDoc | null>(null);     // the loaded PDF; dropped when its text is edited
  const [drawing, setDrawing] = useState("");
  const [reply, setReply] = useState("");              // an AI's reply, to put the originals back into
  const [manual, setManual] = useState<Box[]>([]);         // boxes drawn on the page preview
  const [coverUnclear, setCoverUnclear] = useState(true);  // black out words the OCR could not read
  const [copied, setCopied] = useState(false);
  const viewer = useRef<ViewerHandle>(null), searchBox = useRef<HTMLInputElement>(null), exportRef = useRef<HTMLElement>(null);

  const style = styleOverride ?? styleFor(policy);
  const scanned = scan !== null && review.text === text;
  const spans = scanned ? review.spans : NO_SPANS;   // a stable empty list: a fresh [] each render re-ran the leak-check effect forever

  useEffect(() => { count("visit_redact"); setPolicyState(loadPolicy()); setLoaded(true); try { setColors(localStorage.getItem("redactd.colors") === "1"); setPeek(localStorage.getItem("redactd.peek") !== "0"); } catch { /* private mode */ } }, []);
  const chooseColors = (v: boolean) => { setColors(v); try { localStorage.setItem("redactd.colors", v ? "1" : "0"); } catch { /* keep in memory */ } };
  const choosePeek = (v: boolean) => { setPeek(v); try { localStorage.setItem("redactd.peek", v ? "1" : "0"); } catch { /* keep in memory */ } };
  const showSettings = (v: boolean) => { setSettingsOpen(v); setTab(v ? "settings" : "text"); };
  useEffect(() => {
    const ping = () => serverHealth().then((h) => setServerUp(!!h));
    ping(); setOnline(navigator.onLine);
    const on = () => { setOnline(true); ping(); }, off = () => setOnline(false);
    window.addEventListener("online", on); window.addEventListener("offline", off);
    return () => { window.removeEventListener("online", on); window.removeEventListener("offline", off); worker.current?.terminate(); abort.current?.abort(); };
  }, []);

  // ---- applying the policy to raw findings (also after a preset / terms change, keeping the user's decisions)
  const apply = useCallback((raw: Span[], doc: string, pol: UserPolicy, keep?: { rejected: Set<string>; approved: Set<string>; manual: Span[] }) => {
    const fin = finalize(doc, raw, optionsFor(pol));
    dispatch({ type: "load", text: doc, spans: fin, rejected: keep?.rejected, approved: keep?.approved, autoKeep: pol.strictness === "light" ? new Set(doubtfulValues(doc, fin).keys()) : undefined });
    if (keep?.manual.length) dispatch({ type: "add", spans: keep.manual });
  }, []);
  const setPolicy = useCallback((p: UserPolicy) => {
    setPolicyState(p); savePolicy(p); setStyleOverride(null);
    if (scan && review.text === text) apply(scan.raw, text, p, { rejected: rejectedKeys(review), approved: approvedKeys(review), manual: review.spans.filter((s) => s.source === "manual") });
  }, [scan, review, text, apply]);

  // ---- loading a document
  const resetDoc = (t: string, name: string) => { setPdf(null); setManual([]); setReply(""); setText(t); setFileName(name); setScan(null); setEditing(false); setError(null); setAttach(null); setView("review"); setDismissed(new Set()); };
  async function onFile(f: File, includeAttachments = false) {
    setError(null);
    try {
      if (PDF.test(f.name) || PICTURE.test(f.name)) {      // read here in the browser: the file itself is never uploaded
        setProgress({ stage: "Reading the file", pct: 20 });
        const bytes = new Uint8Array(await f.arrayBuffer());
        const reading = (n: number, of: number) => setProgress({ stage: `Reading the picture: page ${n} of ${of}`, pct: 20 + (70 * (n - 1)) / of });
        let doc = PDF.test(f.name) ? await readPdf(bytes) : await readPictures(bytes, reading);
        if (!doc.text) doc = await readPictures(doc, reading);
        setProgress(null);
        if (doc.text.length > MAX_BYTES) throw new Error("This PDF holds more than 1 MB of text.");
        resetDoc(doc.text, f.name); setPdf(doc);
        return;
      }
      if (BINARY.test(f.name) || (EMAIL.test(f.name) && where === "server")) {
        if (where !== "server") throw new Error(`${f.name.split(".").pop()?.toUpperCase()} files are converted to text on the server. Switch to “On redactd servers”, or save the file as text first.`);
        if (f.size > 10_000_000) throw new Error("This file is larger than 10 MB.");
        setProgress({ stage: "Extracting text", pct: 30 });
        const r = await extractOnServer(f, includeAttachments);
        setProgress(null);
        if (r.text.length > MAX_BYTES) throw new Error(`The extracted text is ${(r.text.length / 1e6).toFixed(2)} MB; the limit is 1 MB.`);
        resetDoc(r.text, f.name);
        if (r.attachments > 0 && !r.attachments_included) setAttach({ file: f, count: r.attachments });
        return;
      }
      if (f.size > MAX_BYTES) throw new Error(`This file is ${(f.size / 1e6).toFixed(2)} MB; the limit is 1 MB.`);
      const t = await f.text();
      if (t.slice(0, 4000).includes(String.fromCharCode(0))) throw new Error("This looks like a binary file. Supported: text, CSV, JSON, XML, EML, and PDF, and pictures, DOCX / MSG via the server.");
      resetDoc(t, f.name);
    } catch (e) { setProgress(null); setError(e instanceof Error ? e.message : String(e)); }
  }

  // ---- scanning
  async function runScan() {
    setError(null); setScan(null); setLeaks([]);
    const doc = text, t0 = performance.now(), opts = optionsFor(policy);
    const done = (raw: Span[], versions: Record<string, string>) => {
      setScan({ raw, ms: performance.now() - t0, versions: { ...versions, "rules (browser)": RULES_VERSION }, where, mode, domain: policy.domain });
      count(where === "server" ? "scan_server" : "scan_device");
      apply(raw, doc, policy); setProgress(null); setEditing(false); setTab("text");
      setView(window.matchMedia("(min-width: 1100px)").matches ? "diff" : "review");   // side by side where it fits
      setAnnounce("Scan complete. Review the findings."); setTimeout(() => viewer.current?.focus(), 50);
    };
    setProgress({ stage: where === "server" ? "Sending" : "Starting", pct: 1 });
    if (where === "server") {
      abort.current = new AbortController();
      try {
        const r = await detectOnServer(doc, mode, opts, (stage, pct) => setProgress({ stage, pct }), abort.current.signal, policy.domain);
        done(r.spans, r.versions ?? {});
      } catch (e) {
        setProgress(null);
        if ((e as Error).name !== "AbortError") setError(navigator.onLine ? (e instanceof TypeError ? "Could not reach the redactd server. Check your connection, or switch to on-device processing." : (e as Error).message) : "You are offline. Switch to on-device processing or reconnect.");
      }
      return;
    }
    worker.current ??= new Worker(new URL("../../workers/detect.worker.ts", import.meta.url), { type: "module" });
    worker.current.onmessage = (e: MessageEvent<WorkerResponse>) => {
      const m = e.data;
      if (m.kind === "progress") setProgress({ stage: m.stage, pct: m.pct });
      else if (m.kind === "error") { setError(`On-device detection failed: ${m.message}`); setProgress(null); }
      else done(m.spans, m.versions ?? {});
    };
    worker.current.onerror = () => { setError("On-device detection could not start in this browser."); setProgress(null); };
    worker.current.postMessage({ kind: "detect", text: doc, mode, sensitivity: opts.sensitivity, domain: policy.domain });
  }
  function cancel() { abort.current?.abort(); worker.current?.terminate(); worker.current = null; setProgress(null); }

  // ---- derived output
  const accepted = useMemo(() => spans.filter((s) => s.accepted), [spans]);
  const result = useMemo(() => (scanned ? render(text, accepted, style) : null), [scanned, accepted, text, style]);
  const replacements = useMemo(() => (scanned ? replacementsFor(text, spans, style) : []), [scanned, text, spans, style]);
  const sameCount = useMemo(() => { const m = new Map<string, number>(); for (const s of spans) { const v = text.slice(s.start, s.end); m.set(v, (m.get(v) ?? 0) + 1); } return m; }, [spans, text]);

  // leak check: every redacted value is searched for again in the output.
  useEffect(() => {
    if (!result) { setLeaks((l) => (l && l.length === 0 ? l : [])); return; }
    let cancelled = false; setLeaks(null);
    // regions of the output the user chose to keep (rejected findings) are intentional, not leaks
    const kept: [number, number][] = []; let delta = 0, k = 0;
    const acc = accepted;
    for (const s of spans) {
      if (s.accepted) { const m = result.marks[k++]; if (m) delta = m[1] - s.end; }
      else kept.push([s.start + delta, s.end + delta]);
    }
    // one pass over the output for all values (lib/redact.ts occurrencesMany); deferred so typing and clicks stay instant
    const h = setTimeout(() => { if (!cancelled) setLeaks(leakCheck(result.output, acc.map((s) => text.slice(s.start, s.end)), kept)); }, 120);
    return () => { cancelled = true; clearTimeout(h); };
  }, [result, accepted, spans, text]);

  // ---- review actions
  const doubts = useMemo(() => doubtfulValues(text, spans), [text, spans]);
  const isDoubt = useCallback((s: ReviewSpan) => doubts.has(text.slice(s.start, s.end)), [doubts, text]);
  const dimFn = useMemo(() => (dimSure && doubts.size ? (s: ReviewSpan) => !isDoubt(s) : undefined), [dimSure, doubts, isDoubt]);
  const among = useMemo(() => (dimFn ? isDoubt : undefined), [dimFn, isDoubt]);
  const keepDoubts = () => { dispatch({ type: "setAll", accepted: false, among: isDoubt }); setAnnounce("Doubtful findings left visible. Undo brings them back."); };
  const remember = (list: "allowTerms" | "customTerms", value: string) => {
    const v = value.trim();
    const drop = (xs: string[]) => xs.filter((x) => x.toLowerCase() !== v.toLowerCase());
    setPolicy({ ...policy, allowTerms: drop(policy.allowTerms), customTerms: drop(policy.customTerms), [list]: [...drop(policy[list]), v] });
    setTermsVersion((n) => n + 1); dispatch({ type: "focus", id: -1 });
    setAnnounce(`Saved to “${list === "allowTerms" ? "Never" : "Always"} redact” in Settings.`);
  };
  const focused = review.focus >= 0 ? spans[review.focus] : undefined;
  const mayIdentify = useMemo(() => (scanned ? identifying(text, spans).filter((x) => !dismissed.has(x.key)) : []), [scanned, text, spans, dismissed]);
  // every finding, including the kinds this mode leaves visible (they can still point to someone)
  const everything = useMemo(() => (scan && scanned ? finalize(text, scan.raw, { ...optionsFor(policy), excludeTypes: [] }) : []), [scan, scanned, text, policy]);
  const aboutPeople = useMemo(() => {
    if (!scanned) return [];
    const extra = everything.filter((f) => !some(spans, f, () => true));
    const covered = (f: Found) => some(accepted, f, (x) => x.start <= f.start && x.end >= f.end);
    return personWarnings(text, [...spans, ...extra], covered).filter((x) => !dismissed.has(x.key));
  }, [scanned, everything, spans, accepted, text, dismissed]);
  const hideDetails = (found: Found[]) => {
    dispatch({ type: "add", spans: found.map((f) => ({ start: f.start, end: f.end, type: f.type, source: "manual", score: null, label: "manual", why: ["you hid this person's details"], sources: ["manual"] })) });
    setAnnounce("Their details are hidden. Undo brings them back.");
  };
  const showSentence = (at: { start: number; end: number }) => {
    const first = spans.find((x) => x.start >= at.start && x.start < at.end);
    if (!first) return;
    setView((v) => (v === "pages" ? "review" : v));
    dispatch({ type: "focus", id: first.id }); setTimeout(() => viewer.current?.scrollToSpan(first.id), 0);
  };
  const hideSentence = (at: { start: number; end: number }) => {
    dispatch({ type: "add", spans: [{ start: at.start, end: at.end, type: "DEMOGRAPHIC", source: "manual", score: null, label: "manual", why: ["you hid this sentence"], sources: ["manual"] }] });
    setAnnounce("Sentence hidden. Undo brings it back.");
  };
  const addSelection = () => {
    const sel = viewer.current?.selection();
    if (!sel) { setAnnounce("Select some text in the document first."); return; }
    dispatch({ type: "add", spans: [{ ...sel, type: addType, source: "manual", score: null, label: "manual", why: ["added by you"], sources: ["manual"] }] });
    window.getSelection()?.removeAllRanges(); setAnnounce(`Added as ${TYPE_INFO[addType].short}.`);
  };
  const doSearch = () => {
    const found = searchSpans(text, search ?? "", addType);
    if (found.length) { dispatch({ type: "add", spans: found }); setAnnounce(`${found.length} match${found.length === 1 ? "" : "es"} redacted as ${TYPE_INFO[addType].short}.`); setSearch(null); viewer.current?.focus(); }
    else setAnnounce("No matches.");
  };

  // ---- keyboard-first review (task D2)
  useEffect(() => {
    if (!scanned) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      if (typing(e.target)) { if (e.key === "Escape") { (e.target as HTMLElement).blur(); setSearch(null); viewer.current?.focus(); } return; }
      if (document.querySelector("[role=dialog]")) return;
      const k = e.key, f = review.focus;
      const act = (fn: () => void) => { e.preventDefault(); fn(); };
      if (k === "j" || k === "ArrowDown") act(() => dispatch({ type: "move", dir: 1, among }));
      else if (k === "k" || k === "ArrowUp") act(() => dispatch({ type: "move", dir: -1, among }));
      else if (k === "n") act(() => dispatch({ type: "move", dir: 1, among: isDoubt }));
      else if (k === "x" && f >= 0) act(() => dispatch({ type: "toggle", id: f }));
      else if (k === "X" && f >= 0) act(() => dispatch({ type: "toggleValue", id: f }));
      else if (k === "a" && focused) act(() => { dispatch({ type: "setType", piiType: focused.type, accepted: true }); setAnnounce(`All ${TYPE_INFO[focused.type].label} will be redacted.`); });
      else if (k === "A" && focused) act(() => { dispatch({ type: "setType", piiType: focused.type, accepted: false }); setAnnounce(`All ${TYPE_INFO[focused.type].label} kept.`); });
      else if (k === "u") act(() => { dispatch({ type: "undo" }); setAnnounce("Undone."); });
      else if (k === "U") act(() => { dispatch({ type: "redo" }); setAnnounce("Redone."); });
      else if (k === "/") act(() => { setSearch(""); setTimeout(() => searchBox.current?.focus(), 0); });
      else if (k === "?") act(() => setHelp(true));
      else if (k === "d") act(() => setView((v) => (v === "diff" ? "review" : "diff")));
      else if (k === "e") act(() => { exportRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }); exportRef.current?.querySelector<HTMLElement>("button")?.focus(); });
      else if (/^[1-9]$/.test(k) && f >= 0 && TYPES[+k - 1]) act(() => dispatch({ type: "retype", id: f, piiType: TYPES[+k - 1] }));
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [scanned, review.focus, focused, among, isDoubt]);

  // ---- export
  const versions = scan?.versions ?? {};
  const report = async () => buildReport({ sha256: result ? await sha256(result.output) : undefined, chars: text.length, fileName, where: scan?.where ?? where, mode: scan?.mode ?? mode, ms: scan?.ms ?? null, versions, presetName: presetById(policy.presetId).name, documentType: DOMAINS[policy.domain].name,
    style, options: optionsFor(policy), spans, leaks: leaks?.length ?? 0 });
  const strength = passwordStrength(password);
  async function downloadKey() {
    if (!result || strength.score < 1) return;
    download(`${baseName(fileName)}.redactd-key.json`, JSON.stringify(await sealVault(result.vault, password)), "application/json");
    setAnnounce("Restore key downloaded. Keep it and its password safe.");
  }
  async function copyOut() {
    if (!result) return;
    try { await navigator.clipboard.writeText(result.output); count("copy"); setCopied(true); setAnnounce("Redacted text copied."); setTimeout(() => setCopied(false), 2000); }
    catch { setError("Copying was blocked by the browser. Use Download instead."); }
  }
  const leakFail = !!leaks?.length;
  const asPdf = pdf && pdf.text === text ? pdf : null;     // a PDF, scan or picture whose text is as it was read
  const picture = !!asPdf && asPdf.kind !== "pdf";
  const targets = () => spans.map((x) => ({ start: x.start, end: x.end, id: x.id, label: style === "block" || !x.accepted ? "" : replacements[x.id] ?? "" }));
  const pageBoxes = useMemo(() => (asPdf && scanned ? viewBoxes(asPdf, targets()).map((b) => ({ ...b, off: !spans[b.span!]?.accepted })) : []),
    [asPdf, scanned, spans, replacements, style]);
  const covered = () => [...manual, ...(picture && coverUnclear ? asPdf!.unclear ?? [] : [])];
  async function downloadPdf() {
    if (!asPdf || !result) return;
    setError(null);
    try {
      const shown = new Set(spans.filter((x) => !x.accepted).map((x) => text.slice(x.start, x.end)));
      const hidden = [...new Set(accepted.map((x) => text.slice(x.start, x.end)))].filter((v) => !shown.has(v));
      const made = await redactPages(asPdf, targets().filter((t) => spans[t.id].accepted), covered(), (n, of) => setDrawing(`Page ${n} of ${of}`),
        picture ? async (canvas, n) => {      // read our own output: nothing hidden may still be legible
          setDrawing(`Checking page ${n + 1}`);
          const left = await stillReadable(canvas, hidden);
          if (left.length) throw new Error(`Page ${n + 1} still shows a value that should be hidden. Draw a box over it on the Pages view, then download again.`);
        } : undefined);
      download(`${baseName(fileName)}.redacted.${made.ext}`, made.bytes as Uint8Array<ArrayBuffer>, made.type);
      setAnnounce("Redacted file downloaded."); count("pdf_download");
    } catch (e) { setError(e instanceof Error ? e.message : String(e)); }
    finally { setDrawing(""); }
  }

  // ================================================================== building blocks
  const reviewing = scanned && !editing;   // the middle panel shows the findings view; otherwise the text editor
  const columnar = useMemo(() => isColumnar(text, fileName), [text, fileName]);
  const counts = useMemo(() => countsByType(spans), [spans]);
  const editorEl = text.length > 100_000
    ? <pre className="mono ws-fill overflow-auto rounded-lg border p-3 text-xs muted" style={{ borderColor: "var(--border)", background: "var(--surface)" }} aria-label="Start of the document">{text.slice(0, 20_000)}…</pre>
    : <>
        <label htmlFor="doc" className="sr-only">Document text</label>
        <textarea id="doc" className={`input ws-fill ws-editor ${columnar ? "mono" : ""}`} placeholder="Drop a file here, or paste an email, contract, payroll record, statement, clinical note, chat log…" value={text} spellCheck={false}
          onChange={(e) => { setText(e.target.value.slice(0, MAX_BYTES)); setScan(null); setPdf(null); setManual([]); }} />
      </>;
  const fileInput = (
    <label className="btn btn-sm cursor-pointer">
      Open file
      <input type="file" className="sr-only" accept=".txt,.md,.csv,.tsv,.json,.jsonl,.log,.eml,.xml,.yaml,.yml,.html,.docx,.pdf,.msg,.png,.jpg,.jpeg,.webp,text/*"
        onChange={(e) => { const f = e.target.files?.[0]; if (f) onFile(f); e.target.value = ""; }} />
    </label>
  );
  const attachAlert = attach && (
    <div className="alert alert-info flex flex-wrap items-center gap-3" role="status">
      <span>This email has {attach.count} attachment{attach.count === 1 ? "" : "s"}. Only the file name{attach.count === 1 ? " is" : "s are"} included so far.</span>
      <button type="button" className="btn btn-sm" onClick={() => onFile(attach.file, true)}>Also read attachment contents</button>
      <button type="button" className="btn btn-ghost btn-sm" onClick={() => setAttach(null)}>No thanks</button>
    </div>
  );
  const needsGliner = mode === "thorough" || (mode === "standard" && policy.domain !== "general");
  const modelMb = mode === "rules" ? 0 : modelMegabytes([hasModel("redactd-small") ? "redactd-small" : "openmed-small", ...(needsGliner ? ["gliner"] : [])]);
  const strictness = (
    <Segmented label="How much to hide" value={policy.strictness} onChange={(v) => setPolicy({ ...policy, strictness: v })} options={STRICTNESS.map((x) => ({ id: x.id, label: x.name }))} />
  );
  const scanButton = (label?: string) => (
    <button type="button" className={`btn ${scanned ? "" : "btn-primary"}`} data-testid="scan" disabled={!text.trim() || !!progress} onClick={runScan}>{progress ? "Scanning…" : label ?? (scanned ? "Scan again" : "Scan for sensitive data")}</button>
  );
  const status = (<>{progress && <Progress pct={progress.pct} stage={progress.stage} onCancel={cancel} />}{error && <p className="alert alert-danger" role="alert">{error}</p>}</>);
  const field = (label: string, control: ReactNode, note?: ReactNode) => (
    <div className="space-y-1.5"><div className="text-xs font-semibold uppercase tracking-wide muted">{label}</div>{control}{note && <p className="text-xs muted">{note}</p>}</div>
  );
  const settings = (
    <div className="ws-settings space-y-4 text-sm">
      {field("Document type", <Segmented label="Document type" value={policy.domain} onChange={(d) => setPolicy({ ...policy, domain: d })} options={DOMAIN_IDS.map((d) => ({ id: d, label: DOMAINS[d].name }))} />,
        `${DOMAINS[policy.domain].description}${policy.domain !== "general" && mode === "rules" ? " (needs Standard or Thorough)" : ""}`)}
      {field("Detection", <Segmented label="Detection mode" value={mode} onChange={setMode} options={MODES.map((m) => ({ id: m.id, label: m.name }))} />, MODES.find((m) => m.id === mode)?.note)}
      {field("Runs on", <Segmented label="Where to process" value={where} onChange={setWhere} options={[{ id: "server", label: "Our server" }, { id: "device", label: "This device" }]} />,
        where === "server" ? "In memory, never stored or logged." : `Never leaves this tab. ${modelMb ? `One-time ${modelMb} MB download.` : ""}`)}
      {!online && <p className="alert alert-warn text-xs" role="status">You are offline. On-device processing still works if its model was downloaded before.</p>}
      {online && where === "server" && serverUp === false && (
        <p className="alert alert-warn text-xs" role="status">The redactd server is not reachable right now. <button type="button" className="link" onClick={() => setWhere("device")}>Process on this device instead</button>.</p>
      )}
      <div className="space-y-1.5">
        <label htmlFor="preset" className="block text-xs font-semibold uppercase tracking-wide muted">Policy</label>
        <select id="preset" className="input" value={policy.presetId} onChange={(e) => setPolicy(choosePreset(policy, e.target.value))}>
          {PRESETS.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
        <p className="text-xs muted">{presetById(policy.presetId).summary}</p>
      </div>
      {field("How much to hide", strictness, strictnessById(policy.strictness).note)}
      <details className="rounded-lg border p-3" style={{ borderColor: "var(--border)" }}>
        <summary className="cursor-pointer font-semibold">Fine-tune</summary>
        <div className="mt-3 space-y-3">
          <Switch checked={policy.keepLast4} onChange={(v) => setPolicy({ ...policy, keepLast4: v })} label="Keep last 4 digits" />
        </div>
      </details>
      <Switch checked={peek} onChange={choosePeek} label="Show originals on hover" hint="Turn off when sharing your screen." />
      <Switch checked={colors} onChange={chooseColors} label="Colour findings by type" hint="Off: one highlight colour, so the text stays easy to read." />
      <p className="text-xs muted">Your policy, terms, review decisions, output and restore key stay in this browser. <a href="/privacy" className="link">Privacy policy</a></p>
    </div>
  );
  const termLists = (
    <details className="rounded-lg border p-3 text-sm" style={{ borderColor: "var(--border)" }}>
      <summary className="cursor-pointer font-semibold">Always / never redact these terms</summary>
      <div className="mt-3 space-y-3">
        <div><label className="label" htmlFor="ct">Always redact</label><textarea id="ct" key={`ct-${loaded}-${termsVersion}`} className="input mono h-20" placeholder="Project names, client names… one per line" defaultValue={policy.customTerms.join("\n")} onChange={(e) => setPolicy({ ...policy, customTerms: parseTerms(e.target.value) })} /></div>
        <div><label className="label" htmlFor="at">Never redact</label><textarea id="at" key={`at-${loaded}-${termsVersion}`} className="input mono h-20" placeholder="Your company name…" defaultValue={policy.allowTerms.join("\n")} onChange={(e) => setPolicy({ ...policy, allowTerms: parseTerms(e.target.value) })} /></div>
      </div>
      <p className="mt-2 text-xs muted">Stored in this browser only; never sent to our servers.</p>
    </details>
  );
  const purpose = (
    <div className="space-y-1.5">
      <h2 id="purpose-h" className="text-sm font-semibold">What are you redacting for?</h2>
      <div role="radiogroup" aria-labelledby="purpose-h" className="ws-purpose">
        {PRESETS.filter((x) => x.purpose).map((x) => (
          <button key={x.id} type="button" role="radio" aria-checked={policy.presetId === x.id} className="choice text-sm font-semibold" onClick={() => setPolicy(choosePreset(policy, x.id))}>{x.name}</button>
        ))}
      </div>
      <p className="text-xs muted">{presetById(policy.presetId).purpose ? "" : `${presetById(policy.presetId).name}: `}{presetById(policy.presetId).summary}</p>
      <p className="text-xs muted">{where === "server" ? "Processed on our server, never stored." : "Processed on this device; nothing is sent."} <button type="button" className="link" onClick={() => showSettings(true)}>Change</button></p>
      {!online && <p className="alert alert-warn text-xs" role="status">You are offline. Open Settings and process on this device.</p>}
      {online && where === "server" && serverUp === false && (
        <p className="alert alert-warn text-xs" role="status">The redactd server is not reachable right now. <button type="button" className="link" onClick={() => setWhere("device")}>Process on this device instead</button>.</p>
      )}
    </div>
  );
  const docBar = text && (
    <div data-testid={reviewing ? "doc-bar" : undefined} className="flex flex-wrap items-center gap-2 text-sm">
      <span className="min-w-0 break-all font-medium">{fileName}</span>
      <span className="muted text-xs">{text.length.toLocaleString("en")} characters</span>
      {reviewing && (
        <label className="flex items-center gap-2">
          <span className="muted">Redacting for</span>
          <select className="input w-auto" aria-label="Redacting for" value={policy.presetId} onChange={(e) => setPolicy(choosePreset(policy, e.target.value))}>
            {PRESETS.map((x) => <option key={x.id} value={x.id}>{x.name}</option>)}
          </select>
        </label>
      )}
      <span className="ml-auto flex gap-1">
        {reviewing && <button type="button" className="btn btn-sm" onClick={() => setEditing(true)}>Edit text</button>}
        {scanned && editing && <button type="button" className="btn btn-sm" onClick={() => setEditing(false)}>Back to review</button>}
        <button type="button" className="btn btn-sm" onClick={() => resetDoc("", "document.txt")}>New document</button>
      </span>
    </div>
  );
  const optionsSummary = `${policy.domain !== "general" ? DOMAINS[policy.domain].name + " · " : ""}${MODES.find((m) => m.id === mode)?.name} · ${where === "server" ? "our server" : "this device"} · ${presetById(policy.presetId).name}${policy.keepLast4 ? " · last 4 kept" : ""}`;

  const leakBadge = (
    <span className={`badge ${leaks === null ? "" : leakFail ? "badge-danger" : "badge-ok"}`} role="status" data-testid="leak-badge">
      {leaks === null ? "Checking output…" : leakFail ? `${leaks.length} redacted value${leaks.length === 1 ? "" : "s"} still present` : "Leak check passed"}
    </span>
  );
  const searchForm = search !== null && (
    <form className="flex flex-1 items-center gap-2" style={{ minWidth: 220 }} onSubmit={(e) => { e.preventDefault(); doSearch(); }}>
      <label htmlFor="search" className="sr-only">Search the document and redact every match</label>
      <input id="search" ref={searchBox} autoFocus className="input" placeholder="Text to redact everywhere…" value={search} onChange={(e) => setSearch(e.target.value)} />
      <button type="submit" className="btn btn-sm btn-primary" disabled={search.trim().length < 2}>Redact {search.trim().length >= 2 ? searchSpans(text, search, addType).length : 0} matches</button>
      <button type="button" className="btn btn-ghost btn-sm" onClick={() => setSearch(null)}>Close</button>
    </form>
  );
  const openSearch = () => { setSearch(""); setTimeout(() => searchBox.current?.focus(), 0); };
  const addRow = (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      <label htmlFor="addtype" className="muted">Add as</label>
      <select id="addtype" className="input w-auto" value={addType} onChange={(e) => setAddType(e.target.value as PiiType)}>
        {TYPES.map((t) => <option key={t} value={t}>{TYPE_INFO[t].label}</option>)}
      </select>
      <button type="button" className="btn btn-sm" onClick={addSelection}>Redact selection</button>
      {search === null && <button type="button" className="btn btn-sm" onClick={openSearch}>Search and redact <span className="kbd">/</span></button>}
    </div>
  );
  const viewerEl = (
    <Viewer ref={viewer} text={text} spans={spans} focus={review.focus} mode={view === "pages" ? "diff" : view} replacements={replacements} hidden={hidden} dim={dimFn}
      height="var(--ws-body)" mono={columnar} colorKey={colors}
      onFocus={(id) => dispatch({ type: "focus", id })} onToggle={(id) => dispatch({ type: "toggle", id })} onToggleValue={(id) => dispatch({ type: "toggleValue", id })}
      onRetype={(id, t) => dispatch({ type: "retype", id, piiType: t })} onRemove={(id) => dispatch({ type: "remove", id })}
      peek={peek} onNever={(v) => remember("allowTerms", v)} onAlways={(v) => remember("customTerms", v)}
      sameValueCount={(id) => (spans[id] ? sameCount.get(valueOf({ text }, spans[id])) ?? 1 : 1)} />
  );
  const sidebarEl = (
    <Sidebar text={text} spans={spans} hidden={hidden} doubts={doubts} dimSure={dimSure} onDimSure={setDimSure} onKeepDoubts={keepDoubts}
      onFocus={(id) => { dispatch({ type: "focus", id }); viewer.current?.scrollToSpan(id); }}
      onType={(t, on) => dispatch({ type: "setType", piiType: t, accepted: on })} onAll={(on) => dispatch({ type: "setAll", accepted: on })}
      onHide={(t) => setHidden((h) => { const n = new Set(h); if (n.has(t)) n.delete(t); else n.add(t); return n; })}
      onValue={(v, on) => dispatch({ type: "setValue", value: v, accepted: on })} />
  );
  const diffHeader = view === "diff" && <div className="grid grid-cols-2 text-xs font-semibold uppercase tracking-wide muted" style={{ paddingRight: 14 }}><div className="px-3">Original · click a highlight to keep it</div><div className="px-3">What they receive</div></div>;
  const outputPre = (h: string) => result && (
    <PeekText output={result.output} marks={result.marks} originals={accepted.map((x) => text.slice(x.start, x.end))} on={peek} testId="output" label="Redacted output preview"
      className={`mono ${h} overflow-auto whitespace-pre-wrap break-words rounded-lg border p-3 text-[13px] leading-6`} />
  );
  const styleSeg = <Segmented label="Output style" value={style} onChange={(s) => setStyleOverride(s)} options={[{ id: "placeholder", label: "Reversible [NAME_1]" }, { id: "label", label: "Labels [NAME]" }, { id: "block", label: "Blocks ████" }]} />;
  const downloadBtn = result && (<>
    {asPdf && <button type="button" className="btn btn-primary" disabled={leakFail || leaks === null || !!drawing} onClick={downloadPdf}>{drawing || (asPdf.kind === "image" ? "Download picture" : "Download PDF")}</button>}
    <button type="button" className={`btn ${asPdf ? "" : "btn-primary"}`} disabled={leakFail || leaks === null} onClick={() => { download(redactedName(fileName), result.output); count("text_download"); }}>{asPdf ? "Text only" : "Download"}</button>
  </>);
  const copyBtn = <button type="button" className="btn" disabled={leakFail || leaks === null} onClick={copyOut}>{copied ? "Copied ✓" : "Copy"}</button>;
  const reportBtns = (<>
    <button type="button" className="btn" onClick={async () => download(`${baseName(fileName)}.redaction-report.md`, reportMarkdown(await report()), "text/markdown;charset=utf-8")}>Download report</button>
    <button type="button" className="btn btn-ghost btn-sm" onClick={async () => download(`${baseName(fileName)}.redaction-report.json`, JSON.stringify(await report(), null, 2), "application/json")}>report as JSON</button>
  </>);
  const leakAlert = leakFail && <p className="alert alert-danger" role="alert">A value you are redacting still appears elsewhere in the output. Use “Search and redact” for it, or keep every occurrence, before downloading.</p>;
  const restoreKey = style === "placeholder" && (
    <div className="rounded-lg border p-3" style={{ borderColor: "var(--border)" }}>
      <h3 className="text-sm font-semibold">Restore key <span className="font-normal muted">(optional)</span></h3>
      <p className="mt-1 text-xs muted">Lets you put the original values back later, for example into an AI summary of the redacted text. It is encrypted in this browser with your password. We never see the key or the password.</p>
      <div className="mt-3 flex flex-wrap items-start gap-3">
        <div className="w-full sm:w-72">
          <label htmlFor="pw" className="sr-only">Password for the restore key</label>
          <input id="pw" type="password" className="input" placeholder="Password (8+ characters)" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} aria-describedby="pw-hint" />
          <div className="mt-1 flex gap-1" aria-hidden="true">{[1, 2, 3, 4].map((i) => <span key={i} className="h-1 flex-1 rounded" style={{ background: password && strength.score >= i ? (strength.score >= 3 ? "var(--accent)" : "var(--t-date-bd)") : "var(--border)" }} />)}</div>
          <p id="pw-hint" className="mt-1 text-xs muted" role="status">{password ? `${strength.label}. ${strength.hint}` : "Choose a password you will not lose."}</p>
        </div>
        <button type="button" className="btn" disabled={strength.score < 1 || leakFail} onClick={downloadKey}>Download restore key</button>
      </div>
      <p className="alert alert-warn mt-3 text-xs">If you lose the key file or forget its password, the original values cannot be recovered by anyone, including us.</p>
    </div>
  );
  const replyBox = style === "placeholder" && result && Object.keys(result.vault).length > 0 && (
    <details className="rounded-lg border p-3" style={{ borderColor: "var(--border)" }}>
      <summary className="cursor-pointer text-sm font-semibold">Got an AI reply? Put the originals back</summary>
      <p className="mt-2 text-xs muted">Paste the reply that uses [NAME_1] and the like. It is restored here, in this tab, with no key file.</p>
      <label htmlFor="reply" className="sr-only">Reply with placeholders</label>
      <textarea id="reply" className="input mono mt-2 h-28" value={reply} spellCheck={false} onChange={(e) => setReply(e.target.value)} placeholder="Paste the reply…" />
      {reply.trim() && (<>
        <pre className="mono mt-2 max-h-60 overflow-auto whitespace-pre-wrap break-words rounded-lg border p-3 text-[13px] leading-6" style={{ borderColor: "var(--border)" }} tabIndex={0} aria-label="Restored reply" data-testid="reply-restored">{restore(reply, result.vault)}</pre>
        <button type="button" className="btn btn-sm mt-2" onClick={() => { navigator.clipboard.writeText(restore(reply, result.vault)).then(() => setAnnounce("Restored reply copied."), () => setError("Copying was blocked by the browser.")); }}>Copy restored reply</button>
      </>)}
    </details>
  );
  const announcer = <p className="sr-only" role="status" aria-live="polite">{announce}</p>;
  const shortcuts = help && <ShortcutOverlay onClose={() => setHelp(false)} />;

  // ================================================================== layout: [settings] | document | [findings list]
  return (
    <>
      <h1 className="sr-only">Redact</h1>
      {announcer}
      {scanned && !settingsOpen && (
        <div className="ws-tabs" role="group" aria-label="Panels">
          {([["text", "Text"], ["findings", `Findings (${spans.length})`]] as const).map(([id, label]) => (
            <button key={id} type="button" className="nav-link" aria-pressed={tab === id} onClick={() => setTab(id)}>{label}</button>
          ))}
        </div>
      )}
      <div className="workspace" data-tab={tab} data-list={scanned && listOpen} data-settings={settingsOpen ? "open" : "closed"} data-colors={colors ? "on" : "off"} data-scanned={scanned ? "1" : "0"}>
        <section id="ws-settings" className="ws-left space-y-4 p-4" aria-label="Document settings">
          <div className="flex items-center gap-2">
            <h2 className="font-semibold">Advanced settings</h2>
            <button type="button" className="btn btn-ghost btn-sm ml-auto" onClick={() => showSettings(false)}>Close settings</button>
          </div>
          {settings}
          {termLists}
        </section>

        <section className="ws-main min-w-0 space-y-2" aria-label="Document" onDragOver={(e) => { e.preventDefault(); setDragging(true); }} onDragLeave={() => setDragging(false)}
          onDrop={(e) => { e.preventDefault(); setDragging(false); const f = e.dataTransfer.files?.[0]; if (f) onFile(f); }}>
          {!reviewing && purpose}
          <div className="ws-toolbar card flex flex-wrap items-center gap-2 p-2" role="toolbar" aria-label="Document tools">
            <button type="button" className="btn btn-sm" aria-expanded={settingsOpen} aria-controls="ws-settings" onClick={() => showSettings(!settingsOpen)}>Settings</button>
            {fileInput}
            {!text && <button type="button" className="btn btn-sm" onClick={() => resetDoc(SAMPLE_TEXT, SAMPLE_NAME)}>Try a sample</button>}
            {reviewing && <fieldset className="ml-auto flex min-w-0 flex-wrap items-center gap-2">
              <button type="button" className="btn btn-sm" onClick={() => dispatch({ type: "undo" })} disabled={!review.past.length}>Undo</button>
              <Segmented label="Show" value={view} onChange={setView} options={[{ id: "review", label: "Original" }, { id: "output", label: "Redacted" }, { id: "diff", label: "Side by side" }, ...(asPdf ? [{ id: "pages" as const, label: "Pages" }] : [])]} />
              <button type="button" className="btn btn-sm" onClick={openSearch}>Find &amp; redact</button>
              <button type="button" className="ws-listbtn btn btn-sm" aria-pressed={listOpen} onClick={() => setListOpen((v) => !v)}>Findings list</button>
            </fieldset>}
            <button type="button" className="ws-help btn btn-ghost btn-sm" onClick={() => setHelp(true)} aria-label="Keyboard shortcuts">?</button>
          </div>
          {docBar}
          {reviewing && (
            <div className="flex flex-wrap items-center gap-2 text-sm" data-testid="strictness">
              <span className="muted">Hide</span>{strictness}
              {doubts.size > 0 && (<>
                <span className="muted" role="status">{doubts.size} doubtful value{doubts.size === 1 ? "" : "s"}{policy.strictness === "light" ? " (starting visible)" : ""}</span>
                <button type="button" className="btn btn-ghost btn-sm" onClick={() => { setListOpen(true); setDimSure(true); setTab("findings"); }}>Check them</button>
                {accepted.some(isDoubt) && <button type="button" className="btn btn-ghost btn-sm" onClick={keepDoubts}>Keep all visible</button>}
              </>)}
            </div>
          )}
          {reviewing && (
            <div className="flex flex-wrap items-center gap-1.5" role="group" aria-label="Redact by category">
              <h2 className="sr-only">{accepted.length} of {spans.length} found items redacted</h2>
              {TYPES.filter((t) => counts[t]).map((t) => {
                const c = counts[t]!, all = c.on === c.n;
                return (
                  <button key={t} type="button" className={`cat t-${TYPE_INFO[t].token}`} aria-pressed={all} title={all ? `Keep all ${TYPE_INFO[t].label}` : `Redact all ${TYPE_INFO[t].label}`}
                    onClick={() => dispatch({ type: "setType", piiType: t, accepted: !all })}>
                    <span className="swatch" aria-hidden="true" />{TYPE_INFO[t].label} <span className="muted">{all ? c.n : `${c.on}/${c.n}`}</span>
                  </button>
                );
              })}
              <span className="sr-only" data-testid="summary">{accepted.length} of {spans.length} findings will be redacted</span>
            </div>
          )}
          {!text && (
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <span className="muted">Or start from an example:</span>
              {EXAMPLES.map((x) => <button key={x.name} type="button" className="btn btn-sm" onClick={() => resetDoc(x.text, x.name)}>{x.label}</button>)}
            </div>
          )}
          {reviewing && mayIdentify.length + aboutPeople.length > 0 && (
            <details className="alert alert-warn text-xs" data-testid="may-identify">
              <summary className="cursor-pointer font-semibold">May identify someone: {mayIdentify.length + aboutPeople.length} to check</summary>
              <ul className="mt-2 max-h-48 space-y-2 overflow-auto">
                {aboutPeople.map((x) => (
                  <li key={x.key} className="space-y-1">
                    <p className="break-words font-semibold">About “{x.name}”</p>
                    <p className="muted">{x.why}</p>
                    <div className="flex flex-wrap gap-2">
                      <button type="button" className="btn btn-sm" onClick={() => showSentence(x.at)}>Show</button>
                      {x.visible.length > 0 && <button type="button" className="btn btn-sm" onClick={() => hideDetails(x.visible)}>Hide their details</button>}
                      <button type="button" className="btn btn-ghost btn-sm" onClick={() => setDismissed((d) => new Set(d).add(x.key))}>It’s fine</button>
                    </div>
                  </li>
                ))}
                {mayIdentify.map((x) => (
                  <li key={x.start} className="space-y-1">
                    <p className="break-words">“{x.key.length > 160 ? x.key.slice(0, 160) + "…" : x.key}”</p>
                    <p className="muted">{x.why}</p>
                    <div className="flex flex-wrap gap-2">
                      <button type="button" className="btn btn-sm" onClick={() => showSentence(x)}>Show</button>
                      <button type="button" className="btn btn-sm" onClick={() => hideSentence(x)}>Hide sentence</button>
                      <button type="button" className="btn btn-ghost btn-sm" onClick={() => setDismissed((d) => new Set(d).add(x.key))}>It’s fine</button>
                    </div>
                  </li>
                ))}
              </ul>
            </details>
          )}
          {reviewing && searchForm}
          {attachAlert}
          {asPdf && reviewing && (
            <div className="alert alert-info space-y-1 text-xs" role="status">
              <p>The redacted file is a picture of each page, so nothing hidden survives and it cannot be searched. Check the <button type="button" className="link" onClick={() => setView("pages")}>Pages view</button> before you share it.</p>
              {picture && <p><strong>Beta:</strong> this text was read from a picture, and reading makes mistakes. Signatures, faces and handwriting are not found: draw boxes over them.</p>}
              {picture && !!asPdf.unclear?.length && <label className="flex items-center gap-2"><input type="checkbox" checked={coverUnclear} onChange={(e) => setCoverUnclear(e.target.checked)} className="h-4 w-4" /> Black out {asPdf.unclear.length} word{asPdf.unclear.length === 1 ? "" : "s"} that could not be read clearly</label>}
              {!picture && asPdf.imagePages.length > 0 && <p><strong>Page{asPdf.imagePages.length === 1 ? "" : "s"} {asPdf.imagePages.slice(0, 12).join(", ")}{asPdf.imagePages.length > 12 ? "…" : ""} contain{asPdf.imagePages.length === 1 ? "s" : ""} pictures. Text inside pictures is not found: draw boxes over it.</strong></p>}
            </div>
          )}
          {reviewing && diffHeader}
          <div className="rounded-xl" style={dragging ? { outline: "2px dashed var(--accent)", outlineOffset: 2 } : undefined}>
            {reviewing && view === "pages" && asPdf ? (
              <PagePreview doc={asPdf} boxes={pageBoxes} manual={manual} peek={peek} original={(i) => (spans[i] ? text.slice(spans[i].start, spans[i].end) : "")}
                onToggle={(id) => dispatch({ type: "toggleValue", id })} onDraw={(b) => setManual((m) => [...m, b])} onErase={(b) => setManual((m) => m.filter((x) => x !== b))} />
            ) : reviewing ? viewerEl : editorEl}
          </div>
          {reviewing && addRow}
          {status}
          <div className="ws-actions card space-y-3 p-3" data-open={showMore}>
            <div className="flex flex-wrap items-center gap-2">
              {scanButton(scanned ? "Redact again" : "Redact")}
              <span ref={exportRef as RefObject<HTMLSpanElement>} className="flex flex-wrap items-center gap-2">
                {reviewing && result
                  ? <>{downloadBtn}{copyBtn}<button type="button" className="btn btn-ghost btn-sm" aria-expanded={showMore} onClick={() => setShowMore((v) => !v)}>{showMore ? "▾" : "▸"} More</button></>
                  : <><button type="button" className="btn" disabled>Download</button><button type="button" className="btn" disabled>Copy</button></>}
              </span>
              <span className="ml-auto flex flex-wrap items-center gap-2">
                {scan && scan.domain !== policy.domain && <span className="badge badge-warn" role="status">Document type changed: press Redact again to apply it</span>}
                {reviewing && result && leakBadge}
              </span>
            </div>
            {reviewing && leakAlert}
            {reviewing && result && showMore && (
              <div className="space-y-3 border-t pt-3" style={{ borderColor: "var(--border)" }}>
                <p className="text-xs muted">{optionsSummary}</p>
                <div className="flex flex-wrap items-center gap-2">{styleSeg}{reportBtns}</div>
                {outputPre("max-h-64")}
                {replyBox}
{restoreKey}
              </div>
            )}
          </div>
        </section>

        {scanned && (
          <aside className="ws-right" aria-label="Findings">
            <div className="flex min-h-0 flex-1 flex-col">{sidebarEl}</div>
          </aside>
        )}
      </div>
      {shortcuts}
    </>
  );
}
