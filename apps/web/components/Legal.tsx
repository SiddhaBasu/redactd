import type { ReactNode } from "react";
import { CONTACT, IS_DRAFT, UPDATED } from "../lib/site";
import { PageHeader } from "./Site";

export function LegalPage({ title, intro, children }: { title: string; intro: string; children: ReactNode }) {
  return (
    <>
      <PageHeader eyebrow="Trust" title={title}>{intro}</PageHeader>
      <article className="container-x py-8">
        <div className="mx-auto max-w-3xl space-y-8">
          {IS_DRAFT && <p className="alert alert-warn text-sm">Draft: the operator details on this page are not complete yet.</p>}
          {children}
          <p className="text-xs muted">Last updated {UPDATED}.</p>
        </div>
      </article>
    </>
  );
}
export function Section({ title, children }: { title: string; children: ReactNode }) {
  return <section className="space-y-2 text-sm"><h2 className="text-lg font-semibold">{title}</h2>{children}</section>;
}
export function Contact() {
  return CONTACT ? <a className="link" href={`mailto:${CONTACT}`}>{CONTACT}</a> : <strong>[contact email not set]</strong>;
}
