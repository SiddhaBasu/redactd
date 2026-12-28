import Link from "next/link";
import { Demo } from "../components/Demo";

const teams: [string, string, string][] = [
  ["HR", "Offer letters, payroll queries, grievance notes", "Share a case with a manager or adviser without sharing names, bank details or home addresses."],
  ["Legal", "Contracts, witness statements, correspondence", "Every finding is listed with why it was flagged, and a report records what was removed without repeating the values."],
  ["Finance", "Statements, payment files, dispute emails", "Card, account and IBAN numbers are checked against their checksums, and you can keep the last four digits."],
];
const steps: [string, string][] = [
  ["Add a document", "Paste text, or open a file up to 1 MB. Word, PDF and Outlook files are read and returned as text."],
  ["Check what was found", "Names, contact details, IDs and account numbers are highlighted. Keep, remove or add your own."],
  ["Take the clean copy", "Download or copy it. If you chose placeholders, a password-protected key can restore the originals."],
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
      <section className="container-x grid items-center gap-10 py-14 lg:grid-cols-[1fr_1.05fr] lg:py-20">
        <div className="space-y-6">
          <h1 className="display text-balance text-4xl sm:text-5xl lg:text-6xl">Black out what&rsquo;s private <span className="underline-bar">before you send it.</span></h1>
          <p className="max-w-lg text-lg muted">redactd finds the names, numbers and addresses in a document, lets you check each one, and gives you a copy that is safe to share. No sign-up.</p>
          <div className="flex flex-wrap items-center gap-4">
            <Link href="/redact" className="btn btn-primary btn-lg">Redact a document</Link>
            <Link href="/restore" className="link text-sm">Restore one you redacted earlier</Link>
          </div>
          <p className="text-sm muted">Nothing is stored. No hosted AI model reads your text. You can run it entirely in your browser.</p>
        </div>
        <Demo />
      </section>

      <section id="features" className="scroll-mt-20 border-y" style={{ borderColor: "var(--border)", background: "var(--surface)" }}>
        <div className="container-x py-14">
          <h2 className="display text-3xl">For the files that leave your team</h2>
          <dl className="mt-8">
            {teams.map(([team, docs, why]) => (
              <div key={team} className="grid gap-2 border-t py-5 md:grid-cols-[10rem_1fr_1.4fr] md:gap-8" style={{ borderColor: "var(--border)" }}>
                <dt className="display text-2xl">{team}</dt>
                <dd className="font-medium">{docs}</dd>
                <dd className="muted">{why}</dd>
              </div>
            ))}
          </dl>
          <p className="muted text-sm">Not on a team? It works the same for a tenancy email, a medical letter or a chat you want to paste somewhere.</p>
        </div>
      </section>

      <section id="how" className="container-x scroll-mt-20 py-14">
        <h2 className="display text-3xl">How it works</h2>
        <ol className="mt-8 grid gap-8 md:grid-cols-3">
          {steps.map(([t, body], i) => (
            <li key={t} className="border-t-2 pt-4" style={{ borderColor: "var(--fg)" }}>
              <p className="display text-4xl" aria-hidden="true">{i + 1}</p>
              <h3 className="mt-3 font-semibold">{t}</h3>
              <p className="mt-1.5 muted">{body}</p>
            </li>
          ))}
        </ol>
      </section>

      <section id="modes" className="container-x scroll-mt-20 pb-14">
        <h2 className="display text-3xl">How hard should it look?</h2>
        <div className="mt-6 grid gap-px overflow-hidden rounded-lg border md:grid-cols-3" style={{ borderColor: "var(--border)", background: "var(--border)" }}>
          {modes.map((m) => (
            <div key={m.name} className="p-5" style={{ background: "var(--surface)" }}>
              <h3 className="flex items-center gap-2 text-lg font-semibold">{m.name}{m.tag && <span className="badge">{m.tag}</span>}</h3>
              <p className="mt-1 text-sm muted">{m.what}</p>
              <ul className="mt-3 list-disc space-y-1 pl-4 text-sm">{m.points.map((p) => <li key={p}>{p}</li>)}</ul>
            </div>
          ))}
        </div>
      </section>

      {/* privacy band */}
      <section id="privacy" className="scroll-mt-20 px-3 sm:px-4">
        <div className="ink container-x overflow-hidden rounded-lg py-14">
          <div className="grid gap-10 px-2 sm:px-6 lg:grid-cols-2">
            <div className="space-y-4">
              <h2 className="text-3xl font-semibold tracking-tight">We cannot show you your documents later, because we do not keep them.</h2>
              <p className="muted">The policy, your custom terms and every review decision stay in your browser. Restore keys are encrypted on your device with PBKDF2-SHA256 and AES-256-GCM.</p>
              <Link href="/privacy" className="btn btn-lg" style={{ background: "transparent", color: "var(--ink-fg)", borderColor: "color-mix(in srgb, var(--ink-fg) 35%, transparent)" }}>Read the data policy</Link>
            </div>
            <ul className="grid gap-3 sm:grid-cols-2">
              {[["In memory only", "Text is scanned in memory and discarded. Never written to disk or logs."],
                ["Browser mode", "Run detection entirely on your device after a one-time model download."],
                ["No training on your data", "Models are trained and tested on public synthetic data only."],
                ["Metadata-only logs", "Logging rejects any field that is not on a fixed list of metadata."]].map(([t, b]) => (
                <li key={t} className="rounded-md p-4" style={{ background: "color-mix(in srgb, var(--ink-fg) 6%, transparent)", border: "1px solid color-mix(in srgb, var(--ink-fg) 12%, transparent)" }}>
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

    </>
  );
}
