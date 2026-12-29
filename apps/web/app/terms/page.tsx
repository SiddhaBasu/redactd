import Link from "next/link";
import { Contact, LegalPage, Section } from "../../components/Legal";
import { LAW, OPERATOR } from "../../lib/site";

export const metadata = { title: "Terms of use — redactd" };

export default function Terms() {
  return (
    <LegalPage title="Terms of use" intro="By using redactd you agree to these terms.">
      <Section title="Who we are">
        <p>redactd is run by {OPERATOR || <strong>[operator name not set]</strong>}. Contact: <Contact />.</p>
      </Section>
      <Section title="What the service does">
        <p>redactd looks for personal and sensitive details in text, shows what it found, and produces a redacted copy.</p>
      </Section>
      <Section title="Check the result yourself">
        <p><strong>Automatic detection misses things.</strong> You must review each document before you share it, and you are responsible for what you share. redactd is not legal or compliance advice, and using it does not by itself make you compliant with any law.</p>
      </Section>
      <Section title="Your documents">
        <p>Your documents and the redacted copies remain yours. We claim no rights in them. How they are handled is set out in the <Link className="link" href="/privacy">privacy policy</Link>.</p>
      </Section>
      <Section title="Acceptable use">
        <ul className="list-disc space-y-1 pl-5">
          <li>Only process documents you have the right to process.</li>
          <li>Do not send US protected health information (HIPAA) to our servers. We do not sign business associate agreements. Process it on your own device or not at all.</li>
          <li>Do not attack or overload the service, get around its limits, or resell access to it.</li>
          <li>Do not use it for anything unlawful.</li>
        </ul>
      </Section>
      <Section title="Availability and limits">
        <p>The service is free and provided as it is. The server has size and daily limits, and we may change, pause or end it at any time. Keep your own copy of every original document and restore key.</p>
      </Section>
      <Section title="Lost restore keys">
        <p>We never receive your restore key or password, so we cannot recover either.</p>
      </Section>
      <Section title="Disclaimer and liability">
        <p>As far as the law allows, we give no warranty of any kind, including that every sensitive detail will be found. We are not liable for indirect or consequential loss, or for loss caused by information left in a document you shared. Our total liability for any claim is limited to the amount you paid us in the 12 months before it. Nothing here limits liability that the law does not allow to be limited, or your rights as a consumer.</p>
      </Section>
      <Section title="Changes and law">
        <p>We may update these terms; the date below shows when. They are governed by the law of {LAW || <strong>[governing law not set]</strong>}.</p>
      </Section>
    </LegalPage>
  );
}
