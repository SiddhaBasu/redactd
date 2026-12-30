import Link from "next/link";
import { Contact, LegalPage, Section } from "../../components/Legal";
import { OPERATOR } from "../../lib/site";

export const metadata = { title: "Privacy policy — redactd" };

const rows: [string, string, string][] = [
  ["Your document text", "Sent over HTTPS, held in memory while it is scanned, then discarded. Never written to disk, a database or a log.", "Never leaves the browser tab."],
  ["Findings (positions and categories)", "Returned to your browser, then discarded. Large files: held in memory for at most 10 minutes, deleted the moment your browser collects them.", "Stay in the tab."],
  ["Policy, custom terms, allow-list", "Not sent. Applied in your browser.", "Saved in this browser's local storage."],
  ["Review decisions and redacted output", "Not sent. Produced in your browser.", "Produced in your browser."],
  ["Restore key and its password", "Not sent. Encrypted in your browser (PBKDF2-SHA256, AES-256-GCM).", "Same."],
  ["Scan records", "Size of the request, number of findings, mode, timing, and a salted hash of your IP address or API key. Deleted after 90 days.", "None about your document. Only the anonymous totals below."],
];

export default function Privacy() {
  return (
    <LegalPage title="Privacy policy" intro="What happens to your data, in plain language. The short version: we cannot show you your documents later, because we do not keep them.">
      <Section title="Who is responsible">
        <p>{OPERATOR || <strong>[operator name not set]</strong>} runs redactd and is responsible for the data described here. Contact: <Contact />.</p>
      </Section>

      <section className="space-y-2">
        <h2 className="text-lg font-semibold">Where your data goes</h2>
        <div className="card overflow-x-auto">
          <table className="w-full text-left text-sm">
            <caption className="sr-only">What each processing mode does with each kind of data</caption>
            <thead><tr className="border-b" style={{ borderColor: "var(--border)" }}><th scope="col" className="p-3">Data</th><th scope="col" className="p-3">On redactd servers</th><th scope="col" className="p-3">On this device only</th></tr></thead>
            <tbody>
              {rows.map(([a, b, c]) => (
                <tr key={a} className="border-b align-top last:border-0" style={{ borderColor: "var(--border)" }}><th scope="row" className="p-3 font-medium">{a}</th><td className="p-3 muted">{b}</td><td className="p-3 muted">{c}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="space-y-2 text-sm">
        <h2 className="text-lg font-semibold">What we never do</h2>
        <ul className="list-disc space-y-1 pl-5">
          <li>We never send your documents to a hosted AI model such as Claude or GPT. Detection uses pattern rules and small open-weight models that we run ourselves, or that run in your browser.</li>
          <li>We never store document text, detected values or restore keys.</li>
          <li>We never write content to logs, error messages, traces or analytics. Our logging code rejects any field that is not on a fixed list of metadata.</li>
          <li>We never use your documents to train or tune models. Training and testing use public synthetic datasets only.</li>
        </ul>
      </section>

      <section className="space-y-2 text-sm">
        <h2 className="text-lg font-semibold">Limits you should know about</h2>
        <ul className="list-disc space-y-1 pl-5">
          <li>Automatic detection is not perfect. Always review the findings; use search-and-redact and custom terms for anything specific to you.</li>
          <li>Placeholders such as [NAME_1] are reversible by anyone who holds both the restore key file and its password. Keep them apart from the redacted file.</li>
          <li>If you lose the restore key or forget its password, nobody can recover the original values.</li>
          <li>PDF files are read and redrawn in your browser: the file is not uploaded, though in server mode its text is sent for scanning. Word and Outlook files are converted to text on the server. Email attachments are listed by name; their content is read only if you ask.</li>
          <li>Screenshots, pictures and scanned PDFs are read in your browser. The picture is never uploaded, though in server mode the text read from it is sent for scanning. Reading pictures is in beta and makes mistakes: check every page, and draw boxes over signatures, faces and handwriting.</li>
          <li>An AI reply you paste back to restore names stays in your browser and is not sent anywhere.</li>
        </ul>
      </section>
      <Section title="Anonymous totals">
        <p>To learn whether the site is used, we count how often a page is opened, a scan is run and a result is copied or downloaded. Each is only a name and a daily total: no cookie, no identifier, no IP address, nothing about your document. Your address is used for a moment to stop abuse of the counter and is not saved with it. Turn on “Do Not Track” or Global Privacy Control in your browser and nothing is sent.</p>
      </Section>

      <Section title="The browser extension">
        <p>The redactd extension works inside your browser and keeps the list of replaced values in memory until you close the browser. It sends nothing unless you turn on “find names with our server”; then the text you redact is sent for scanning, held in memory and discarded, as described above. If you turn on the warning for chat sites, the extension reads what you are about to send there and checks it on your device; it is not sent to us or kept.</p>
      </Section>

      <Section title="Why we may use it">
        <p>We process your document only to do what you asked. We keep usage counts and short-lived rate-limit records because we have a legitimate interest in keeping the service running, affordable and protected from abuse.</p>
      </Section>

      <Section title="Companies that help run the service">
        <ul className="list-disc space-y-1 pl-5">
          <li><strong>Vercel</strong> hosts this website. Like any web host, it sees your IP address and which pages you request.</li>
          <li><strong>Fly.io</strong> hosts the server that scans documents, in Virginia, United States. It also sees your IP address.</li>
        </ul>
        <p>If you are outside the United States, using the server sends your data there. To avoid that, choose “This device”. We do not sell your data or use it for advertising.</p>
      </Section>

      <Section title="Cookies and your browser">
        <p>We set no advertising or tracking cookies and run no third-party analytics. Your browser stores your settings and custom terms, and, if you process on your device, the downloaded model files. Clearing site data removes them.</p>
      </Section>

      <Section title="Your rights">
        <p>Depending on where you live, you can ask to see, correct or delete data about you, object to its use, or complain to your data protection authority. Write to <Contact />. We cannot identify you from a salted hash alone, so we may ask for more detail.</p>
      </Section>
      <p><Link href="/redact" className="btn btn-primary">Back to redacting</Link></p>
    </LegalPage>
  );
}
