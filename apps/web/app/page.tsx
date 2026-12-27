import Link from "next/link";
import type { ReactNode } from "react";

// ------------------------------------------------------------------ icons (inline, no external assets)
const I = {
  doc: "M7 3h7l5 5v13a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1Zm7 0v5h5M9 13h7M9 17h5",
  eye: "M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Zm10 3a3 3 0 1 0 0-6 3 3 0 0 0 0 6Z",
  key: "M15 7a4 4 0 1 1-3.9 4.9L4 19v2h3v-2h2v-2h2l1.1-1.1A4 4 0 0 1 15 7Zm1 2.5h.01",
  shield: "M12 3 4 6v6c0 5 3.4 8.3 8 9 4.6-.7 8-4 8-9V6l-8-3Zm-3.5 9 2.5 2.5 4.5-5",
  chip: "M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3M7 6h10a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1Zm3 4h4v4h-4z",
  lock: "M6 11h12a1 1 0 0 1 1 1v8a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1v-8a1 1 0 0 1 1-1Zm2 0V8a4 4 0 1 1 8 0v3",
  check: "m5 12 4.5 4.5L19 7",
  upload: "M12 16V4m0 0-4.5 4.5M12 4l4.5 4.5M5 16v3a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-3",
  scan: "M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3M4 12h16",
  download: "M12 4v12m0 0-4.5-4.5M12 16l4.5-4.5M5 20h14",
};
function Icon({ d, size = 20 }: { d: string; size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={d} /></svg>;
}

// ------------------------------------------------------------------ hero product preview (static markup)
function F({ t, children }: { t: string; children: ReactNode }) { return <span className={`f t-${t}`}>{children}</span>; }
function R({ children }: { children: ReactNode }) { return <span className="rep px-1">{children}</span>; }

function HeroPreview() {
  return (
    <div className="relative" aria-hidden="true">
      <div className="absolute -inset-6 -z-10 rounded-[2rem] opacity-70 blur-2xl" style={{ background: "linear-gradient(120deg, var(--hero-a), var(--hero-b))" }} />
      <div className="card-elev overflow-hidden">
        <div className="flex items-center gap-2 border-b px-4 py-2.5 text-xs" style={{ borderColor: "var(--border)", background: "var(--surface-2)" }}>
          <span className="flex gap-1.5"><i className="block size-2.5 rounded-full" style={{ background: "#f87171" }} /><i className="block size-2.5 rounded-full" style={{ background: "#fbbf24" }} /><i className="block size-2.5 rounded-full" style={{ background: "#34d399" }} /></span>
          <span className="ml-2 font-medium">offer-letter.eml</span>
          <span className="muted">· 7 findings</span>
          <span className="badge badge-ok ml-auto">Leak check passed</span>
        </div>
        <div className="grid sm:grid-cols-[1fr_11rem]">
          <div className="doc space-y-0.5 p-4 text-[12.5px] leading-6" style={{ whiteSpace: "normal" }}>
            <p>From: <F t="name">Maya Okafor</F> &lt;<F t="contact">maya.okafor@northwind.io</F>&gt;</p>
            <p>To: <F t="name">Quill, Ana</F></p>
            <p className="pt-2">Hi <F t="name">Ana</F>, welcome aboard! Your start date is <F t="date">3 March 2027</F>.</p>
            <p>Salary is paid to account <F t="fin">GB29 NWBK 6016 1331 9268 19</F>.</p>
            <p>Please send your NI number (<F t="gov">AB 12 34 56 C</F>) to HR,</p>
            <p>or call me on <F t="contact">2 4 5 9 3 0 1 8 4 3</F>.</p>
            <div className="mt-3 rounded-lg border p-2.5" style={{ borderColor: "var(--border)", background: "var(--surface-2)" }}>
              <p className="mb-1 font-sans text-[11px] font-semibold uppercase tracking-wider muted">Redacted output</p>
              <p>Hi <R>[NAME_2]</R>, welcome aboard! Your start date is <R>[DATE_1]</R>.</p>
            </div>
          </div>
          <div className="hidden space-y-2 border-l p-3 text-xs sm:block" style={{ borderColor: "var(--border)" }}>
            <p className="font-semibold">Findings</p>
            {[["name", "Names", 3], ["contact", "Contact", 2], ["gov", "Government ID", 1], ["fin", "Financial", 1], ["date", "Dates", 1]].map(([t, l, n]) => (
              <div key={t as string} className={`t-${t} flex items-center gap-2`}><span className="swatch" /><span className="flex-1">{l}</span><span className="muted">{n}</span></div>
            ))}
            <div className="mt-3 rounded-md p-2 text-[11px]" style={{ background: "var(--accent-soft)", color: "var(--accent-soft-fg)" }}>
              Restore key sealed with AES-256-GCM
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// ------------------------------------------------------------------ content
const features: [string, string, string][] = [
  [I.doc, "Any kind of document", "Emails, contracts, clinical notes, bank statements, HR files, support tickets, chat logs, CSV and JSON exports, plus Word, PDF and Outlook files."],
  [I.eye, "You review every finding", "Each finding shows its category, which detector found it, how confident it is and why. Step through with the keyboard, fix in bulk, undo anything."],
  [I.key, "Reversible when you want it", "Swap values for placeholders like [NAME_1], use the text anywhere, then put the originals back with a password-encrypted key only you hold."],
  [I.shield, "Checked output", "Every redacted value is searched for again before download. If one survived anywhere, the download is blocked and you are told."],
  [I.chip, "Runs where you choose", "On our server, in memory and never stored. Or entirely in your browser after a one-time model download."],
  [I.lock, "No hosted AI in the loop", "Documents are never sent to a third-party language model. Detection is pattern rules plus small open-weight models we run ourselves."],
];
const steps: [string, string, string][] = [
  [I.upload, "Add a document", "Paste text or drop a file up to 1 MB. Pick the document type so domain-specific identifiers are checked too."],
  [I.scan, "Review the findings", "Names, contact details, IDs, account numbers and more are highlighted. Accept, reject, retype or add your own."],
  [I.download, "Export a clean copy", "Download the redacted text, a report, and optionally a restore key sealed with your password."],
];
const modes: { name: string; tag?: string; what: string; points: string[] }[] = [
  { name: "Fast", what: "Pattern rules with checksums.", points: ["Card, IBAN, SSN, NI, phone, email", "Instant, even on large files", "Structured identifiers only"] },
  { name: "Standard", tag: "Default", what: "Rules plus a compact model.", points: ["Adds names, places and context", "Fast enough for everyday use", "Runs on our server or your device"] },
  { name: "Thorough", tag: "Best recall", what: "Adds a second model.", points: ["Highest recall on hard documents", "Recommended for sensitive files", "Same privacy guarantees"] },
];
const faq: [string, string][] = [
  ["Do you store my documents?", "No. On our server, text is held in memory while it is scanned and then discarded. It is never written to disk, a database or a log. In browser mode it never leaves the tab."],
  ["Is my document sent to ChatGPT, Claude or any other AI service?", "No. Detection uses pattern rules and small open-weight models that we run ourselves, or that run in your browser. No hosted language model ever sees your documents."],
  ["Can I undo a redaction later?", "Yes, if you choose placeholders and download the restore key. The key is encrypted in your browser with your password; we never receive either, so a lost key or password cannot be recovered."],
  ["Which file types are supported?", "Plain text, Markdown, CSV, JSON, XML, logs and email (.eml). Word, PDF and Outlook files are converted to text on the server first. The limit is 1 MB of text."],
  ["Is automatic detection perfect?", "No detector is. That is why every finding is shown for review, why you can add terms and search-and-redact, and why the output is re-checked for leaks before you download it."],
];

export default function Home() {
  return (
    <>
      {/* hero */}
      <section className="hero-bg relative overflow-hidden border-b" style={{ borderColor: "var(--border)" }}>
        <div className="grid-bg pointer-events-none absolute inset-0 opacity-60" aria-hidden="true" />
        <div className="container-x relative grid items-center gap-12 py-16 sm:py-20 lg:grid-cols-[1.05fr_1fr] lg:py-24">
          <div className="space-y-6">
            <Link href="/privacy" className="pill"><span className="pill-tag">Private</span> No hosted AI ever sees your documents <span aria-hidden="true">→</span></Link>
            <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl lg:text-6xl" style={{ lineHeight: 1.05 }}>
              Remove personal data from any document, <span className="gradient-text">privately.</span>
            </h1>
            <p className="max-w-xl text-base muted sm:text-lg">
              redactd finds names, contact details, ID numbers, account and card numbers, health information and the context around them,
              lets you check every finding, and gives you a clean copy.
            </p>
            <div className="flex flex-wrap gap-3">
              <Link href="/redact" className="btn btn-primary btn-lg">Start redacting <span aria-hidden="true">→</span></Link>
              <Link href="/restore" className="btn btn-lg">Restore a document</Link>
            </div>
            <ul className="flex flex-wrap gap-x-5 gap-y-2 text-sm muted">
              {["Never stored", "Runs in your browser if you want", "Reversible with your key"].map((t) => (
                <li key={t} className="flex items-center gap-1.5"><span style={{ color: "var(--accent)" }}><Icon d={I.check} size={16} /></span>{t}</li>
              ))}
            </ul>
          </div>
          <HeroPreview />
        </div>
      </section>

      {/* document types strip */}
      <section className="container-x py-10" aria-label="Document types">
        <p className="text-center text-xs font-semibold uppercase tracking-wider muted">Built for the documents that carry personal data</p>
        <ul className="mt-5 flex flex-wrap justify-center gap-2">
          {["Emails", "Contracts", "Clinical notes", "Bank statements", "Payroll & HR", "Support tickets", "Chat logs", "Payment files", "CSV & JSON"].map((t) => (
            <li key={t} className="badge px-3 py-1 text-[13px]">{t}</li>
          ))}
        </ul>
      </section>

      {/* features */}
      <section id="features" className="container-x scroll-mt-20 py-12">
        <div className="mx-auto max-w-2xl text-center">
          <p className="eyebrow">Features</p>
          <h2 className="mt-2 text-3xl font-semibold tracking-tight">Everything you need to share documents safely</h2>
          <p className="mt-3 muted">Detection you can inspect, output you can trust, and nothing kept on our side.</p>
        </div>
        <div className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {features.map(([d, t, body]) => (
            <div key={t} className="card p-5 transition-shadow hover:shadow-[var(--shadow)]">
              <span className="icon-tile"><Icon d={d} /></span>
              <h3 className="mt-4 font-semibold">{t}</h3>
              <p className="mt-1.5 text-sm muted">{body}</p>
            </div>
          ))}
        </div>
      </section>

      {/* how it works */}
      <section id="how" className="scroll-mt-20 border-y py-16" style={{ borderColor: "var(--border)", background: "var(--surface)" }}>
        <div className="container-x">
          <div className="mx-auto max-w-2xl text-center">
            <p className="eyebrow">How it works</p>
            <h2 className="mt-2 text-3xl font-semibold tracking-tight">From sensitive to shareable in three steps</h2>
          </div>
          <ol className="mt-10 grid gap-6 md:grid-cols-3">
            {steps.map(([d, t, body], i) => (
              <li key={t} className="relative rounded-2xl border p-6" style={{ borderColor: "var(--border)", background: "var(--bg)" }}>
                <div className="flex items-center gap-3">
                  <span className="icon-tile"><Icon d={d} /></span>
                  <span className="text-sm font-semibold muted">Step {i + 1}</span>
                </div>
                <h3 className="mt-4 text-lg font-semibold">{t}</h3>
                <p className="mt-1.5 text-sm muted">{body}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* modes */}
      <section id="modes" className="container-x scroll-mt-20 py-16">
        <div className="mx-auto max-w-2xl text-center">
          <p className="eyebrow">Detection modes</p>
          <h2 className="mt-2 text-3xl font-semibold tracking-tight">Choose the depth of each scan</h2>
          <p className="mt-3 muted">Every mode applies your policy in the browser and re-checks the output for leaks.</p>
        </div>
        <div className="mt-10 grid gap-4 md:grid-cols-3">
          {modes.map((m) => (
            <div key={m.name} className={m.tag === "Best recall" ? "card-elev p-6 ring-2" : "card p-6"} style={m.tag === "Best recall" ? { ["--tw-ring-color" as string]: "var(--accent)" } : undefined}>
              <div className="flex items-center gap-2">
                <h3 className="text-lg font-semibold">{m.name}</h3>
                {m.tag && <span className="badge badge-accent">{m.tag}</span>}
              </div>
              <p className="mt-1 text-sm muted">{m.what}</p>
              <ul className="mt-5 space-y-2.5 text-sm">
                {m.points.map((p) => <li key={p} className="flex gap-2"><span className="mt-0.5" style={{ color: "var(--accent)" }}><Icon d={I.check} size={16} /></span>{p}</li>)}
              </ul>
            </div>
          ))}
        </div>
      </section>

      {/* privacy band */}
      <section id="privacy" className="scroll-mt-20 px-3 sm:px-4">
        <div className="ink container-x overflow-hidden rounded-3xl py-14">
          <div className="grid gap-10 px-2 sm:px-6 lg:grid-cols-2">
            <div className="space-y-4">
              <p className="eyebrow" style={{ color: "var(--ink-muted)" }}>Privacy by design</p>
              <h2 className="text-3xl font-semibold tracking-tight">We cannot show you your documents later, because we do not keep them.</h2>
              <p className="muted">The policy, your custom terms and every review decision stay in your browser. Restore keys are encrypted on your device with PBKDF2-SHA256 and AES-256-GCM.</p>
              <Link href="/privacy" className="btn btn-lg" style={{ background: "transparent", color: "var(--ink-fg)", borderColor: "color-mix(in srgb, var(--ink-fg) 35%, transparent)" }}>Read the data policy</Link>
            </div>
            <ul className="grid gap-3 sm:grid-cols-2">
              {[["In memory only", "Text is scanned in memory and discarded. Never written to disk or logs."],
                ["Browser mode", "Run detection entirely on your device after a one-time model download."],
                ["No training on your data", "Models are trained and tested on public synthetic data only."],
                ["Metadata-only logs", "Logging rejects any field that is not on a fixed list of metadata."]].map(([t, b]) => (
                <li key={t} className="rounded-2xl p-4" style={{ background: "color-mix(in srgb, var(--ink-fg) 6%, transparent)", border: "1px solid color-mix(in srgb, var(--ink-fg) 12%, transparent)" }}>
                  <p className="font-semibold">{t}</p><p className="mt-1 text-sm muted">{b}</p>
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      {/* faq */}
      <section id="faq" className="container-x scroll-mt-20 py-16">
        <div className="grid gap-10 lg:grid-cols-[1fr_1.6fr]">
          <div>
            <p className="eyebrow">FAQ</p>
            <h2 className="mt-2 text-3xl font-semibold tracking-tight">Questions, answered</h2>
            <p className="mt-3 muted">Anything else? The <Link href="/privacy" className="link">data policy</Link> covers every detail of what happens to your data.</p>
          </div>
          <div className="faq divide-y" style={{ borderColor: "var(--border)" }}>
            {faq.map(([q, a]) => (
              <details key={q} className="border-b" style={{ borderColor: "var(--border)" }}>
                <summary>{q}</summary>
                <p className="pb-4 text-sm muted">{a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      {/* final cta */}
      <section className="container-x pb-4">
        <div className="card-elev hero-bg flex flex-col items-center gap-5 px-6 py-12 text-center">
          <h2 className="max-w-xl text-3xl font-semibold tracking-tight">Redact your next document in under a minute</h2>
          <p className="max-w-lg muted">No sign-up. Paste text or drop a file, review the findings, download a clean copy.</p>
          <div className="flex flex-wrap justify-center gap-3">
            <Link href="/redact" className="btn btn-primary btn-lg">Start redacting <span aria-hidden="true">→</span></Link>
            <Link href="/privacy" className="btn btn-lg">How we handle data</Link>
          </div>
        </div>
      </section>
    </>
  );
}
