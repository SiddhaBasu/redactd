import Link from "next/link";
import { CountVisit } from "../components/CountVisit";
import { Charts } from "../components/Charts";
import { Demo } from "../components/Demo";
import { Method } from "../components/Method";
import { Reveal } from "../components/Reveal";

const teams: [string, string, string][] = [
  ["HR", "Offer letters, payroll queries, grievances", "Share the case, not the bank details or home address."],
  ["Legal", "Contracts, statements, correspondence", "A report records what was removed without repeating it."],
  ["Finance", "Statements, payment files, disputes", "Checksum-verified card and account numbers; keep the last four."],
];
const steps: [string, string][] = [
  ["Add", "Paste text or open a file. PDFs stay PDFs, screenshots and scans are read (beta), Word and Outlook come back as text."],
  ["Check", "Every finding is highlighted. Keep, remove or add your own."],
  ["Send", "Download or copy. With placeholders, a password-protected key restores the originals."],
];
const faq: [string, string][] = [
  ["Do you store my documents?", "No. On our server, text is held in memory while it is scanned and then discarded. It is never written to disk, a database or a log. In browser mode it never leaves the tab."],
  ["Is my document sent to ChatGPT, Claude or any other AI service?", "No. Detection uses pattern rules and small open-weight models that we run ourselves, or that run in your browser. No hosted language model ever sees your documents."],
  ["Can I undo a redaction later?", "Yes, if you choose placeholders and download the restore key. The key is encrypted in your browser with your password; we never receive either, so a lost key or password cannot be recovered."],
  ["Which file types are supported?", "Plain text, Markdown, CSV, JSON, XML, logs and email (.eml). PDFs are read in your browser and can be downloaded as redacted PDFs (up to 10 MB and 100 pages). Screenshots, pictures and scanned PDFs are read in your browser too (beta: English, up to 20 pages; tilted or dim photos are refused). Word and Outlook files are converted to text on the server first. The limit is 1 MB of text."],
  ["Is automatic detection perfect?", "No detector is. That is why every finding is shown for review, why you can add terms and search-and-redact, and why the output is re-checked for leaks before you download it."],
];

export default function Home() {
  return (
    <>
      <CountVisit event="visit_home" />
      <div className="aurora">
        <section className="container-x grid items-center gap-10 py-14 lg:grid-cols-[1fr_1.1fr] lg:py-20">
          <div className="space-y-6">
            <a href="#privacy" className="badge px-3 py-1"><span style={{ color: "var(--accent-soft-fg)" }}>Private</span> No hosted AI ever sees your documents →</a>
            <h1 className="display text-4xl sm:text-5xl lg:text-[3.5rem]">Remove personal data from any document, <span className="gradient-text">privately.</span></h1>
            <p className="max-w-lg text-lg muted">redactd finds names, numbers and addresses, lets you check every finding, and gives you a clean copy.</p>
            <div className="flex flex-wrap items-center gap-3">
              <Link href="/redact" className="btn btn-primary btn-lg">Start redacting →</Link>
              <Link href="/restore" className="btn btn-lg">Restore a document</Link>
            </div>
            <ul className="flex flex-wrap gap-x-5 gap-y-1 text-sm muted">
              {["Never stored", "Runs in your browser if you want", "Reversible with your key"].map((x) => <li key={x}>✓ {x}</li>)}
            </ul>
          </div>
          <Demo />
        </section>
      </div>

      <section id="accuracy" className="scroll-mt-20 border-y" style={{ borderColor: "var(--border)", background: "var(--surface)" }}>
        <div className="container-x py-14">
          <h2 className="display text-3xl">What it catches, measured</h2>
          <Charts />
        </div>
      </section>

      <section id="features" className="container-x scroll-mt-20 py-14">
        <h2 className="display text-3xl">For the files that leave your team</h2>
        <div className="mt-6 grid gap-4 md:grid-cols-3">
          {teams.map(([team, docs, why]) => (
            <Reveal key={team} className="rise card p-5">
              <h3 className="display text-2xl">{team}</h3>
              <p className="mt-2 font-medium">{docs}</p>
              <p className="mt-1 muted">{why}</p>
            </Reveal>
          ))}
        </div>
      </section>

      <section id="how" className="container-x scroll-mt-20 py-14">
        <h2 className="display text-3xl">How it works</h2>
        <ol className="mt-8 grid gap-8 md:grid-cols-3">
          {steps.map(([t, body], i) => (
            <li key={t} className="border-t-2 pt-4 min-w-0" style={{ borderColor: "var(--fg)" }}>
              <p className="display text-4xl" aria-hidden="true">{i + 1}</p>
              <h3 className="mt-3 font-semibold">{t}</h3>
              <p className="mt-1.5 muted">{body}</p>
            </li>
          ))}
        </ol>
        <Method />
      </section>

      <section id="modes" className="container-x scroll-mt-20 pb-14">
        <p className="muted"><strong style={{ color: "var(--fg)" }}>Three detection modes.</strong> Fast uses pattern rules and is instant. Standard, the default, adds a compact model for names and context. Thorough adds a second model for hard documents, and is slower.</p>
      </section>

      {/* privacy band */}
      <section id="privacy" className="scroll-mt-20 px-3 sm:px-4">
        <div className="ink container-x overflow-hidden rounded-lg py-14">
          <div className="grid gap-10 px-2 sm:px-6 lg:grid-cols-2">
            <div className="space-y-4">
              <h2 className="display text-3xl">We cannot show you your documents later, because we do not keep them.</h2>
              <p className="muted">The policy, your custom terms and every review decision stay in your browser. Restore keys are encrypted on your device with PBKDF2-SHA256 and AES-256-GCM.</p>
              <Link href="/privacy" className="btn btn-lg" style={{ background: "transparent", color: "var(--ink-fg)", borderColor: "color-mix(in srgb, var(--ink-fg) 35%, transparent)" }}>Read the privacy policy</Link>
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
            <p className="mt-3 muted">Anything else? The <Link href="/privacy" className="link">privacy policy</Link> covers every detail of what happens to your data.</p>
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
