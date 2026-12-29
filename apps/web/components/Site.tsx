"use client";
// Site chrome: logo, sticky header with an active-page state and a mobile menu, footer, and the page header that
// the app pages (Redact, Restore, Data policy) share. Plain links and inline SVG only: no fonts, images or scripts
// from other origins (the CSP and the privacy promise both depend on that).
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { FEEDBACK_URL } from "../lib/site";

export function LogoMark({ size = 28 }: { size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 32 32" aria-hidden="true">
      <defs><linearGradient id="logo-g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="var(--accent)" /><stop offset="1" stopColor="var(--teal)" /></linearGradient></defs>
      <rect width="32" height="32" rx="8" fill="url(#logo-g)" />
      <rect x="7" y="9" width="11" height="3.2" rx="1.6" fill="var(--brand)" />
      <rect x="7" y="14.4" width="18" height="3.2" rx="1.6" fill="var(--brand)" opacity=".55" />
      <rect x="7" y="19.8" width="8" height="3.2" rx="1.6" fill="var(--brand)" />
      <rect x="17" y="19.8" width="8" height="3.2" rx="1.6" fill="var(--brand)" opacity=".55" />
    </svg>
  );
}

export function Logo() {
  return (
    <Link href="/" className="flex items-center gap-2 text-[1.0625rem] font-semibold tracking-tight" aria-label="redactd home">
      <LogoMark /><span>redactd</span>
    </Link>
  );
}

const NAV: [string, string][] = [["/redact", "Redact"], ["/bulk", "Bulk"], ["/restore", "Restore"], ["/privacy", "Privacy"]];

export function SiteHeader() {
  const path = usePathname();
  const [open, setOpen] = useState(false);
  useEffect(() => setOpen(false), [path]);
  const current = (href: string) => (path === href ? "page" : undefined);
  return (
    <header className="site-header">
      <nav aria-label="Main" className={`flex h-16 items-center gap-2 ${path === "/redact" ? "px-4" : "container-x"}`}>
        <Logo />
        <div className="ml-6 hidden items-center gap-1 md:flex">
          {NAV.map(([href, label]) => <Link key={href} href={href} className="nav-link" aria-current={current(href)}>{label}</Link>)}
          <Link href="/#how" className="nav-link">How it works</Link>
          <Link href="/#faq" className="nav-link">FAQ</Link>
        </div>
        <div className="ml-auto flex items-center gap-2">
          {path !== "/redact" && <Link href="/redact" className="btn btn-primary hidden sm:inline-flex">Open redactd</Link>}
          <button type="button" className="btn btn-ghost md:hidden" aria-expanded={open} aria-controls="mobile-nav" aria-label={open ? "Close menu" : "Open menu"} onClick={() => setOpen((v) => !v)}>
            <svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
              {open ? <path d="M5 5l10 10M15 5L5 15" /> : <path d="M3 6h14M3 10h14M3 14h14" />}
            </svg>
          </button>
        </div>
      </nav>
      {open && (
        <div id="mobile-nav" className="container-x pb-3 md:hidden">
          <div className="card flex flex-col p-2">
            {NAV.map(([href, label]) => <Link key={href} href={href} className="nav-link" aria-current={current(href)}>{label}</Link>)}
            <Link href="/#how" className="nav-link">How it works</Link>
            <Link href="/#faq" className="nav-link">FAQ</Link>
            <Link href="/redact" className="btn btn-primary mt-2">Open redactd</Link>
          </div>
        </div>
      )}
    </header>
  );
}

export function SiteFooter() {
  const cols: [string, [string, string][]][] = [
    ["Product", [["/redact", "Redact a document"], ["/bulk", "Bulk redaction"], ["/restore", "Restore originals"], ["/#accuracy", "Accuracy"]]],
    ["Trust", [["/privacy", "Privacy policy"], ["/terms", "Terms of use"], ["/licences", "Licences"], ["/#privacy", "Where your data goes"], ["/#faq", "FAQ"]]],
  ];
  return (
    <footer className="mt-16 border-t" style={{ borderColor: "var(--border)", background: "var(--surface)" }}>
      <div className="container-x grid gap-8 py-10 sm:grid-cols-[1.6fr_1fr_1fr]">
        <div className="max-w-sm space-y-3">
          <Logo />
          <p className="text-sm muted">Private redaction for any document. No hosted AI model ever sees your documents: detection uses pattern rules and small open-weight models that run on our servers or in your browser.</p>
        </div>
        {cols.map(([h, links]) => (
          <div key={h}>
            <h2 className="text-sm font-semibold">{h}</h2>
            <ul className="mt-3 space-y-2 text-sm">
              {links.map(([href, label]) => <li key={href}><Link href={href} className="muted hover:underline">{label}</Link></li>)}
              {h === "Product" && <li><a href={FEEDBACK_URL} className="muted hover:underline" rel="noreferrer">Send feedback</a></li>}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t" style={{ borderColor: "var(--border)" }}>
        <p className="container-x py-4 text-xs muted">Documents are processed in memory and never stored. © {new Date().getFullYear()} redactd</p>
      </div>
    </footer>
  );
}

/** Title band for the app pages. */
export function PageHeader({ eyebrow, title, children, actions }: { eyebrow?: string; title: string; children?: ReactNode; actions?: ReactNode }) {
  return (
    <div className="page-head">
      <div className="container-x flex flex-wrap items-end gap-4 py-7">
        <div className="min-w-0 flex-1 space-y-1.5">
          {eyebrow && <p className="eyebrow">{eyebrow}</p>}
          <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">{title}</h1>
          {children && <div className="max-w-2xl text-sm muted">{children}</div>}
        </div>
        {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
      </div>
    </div>
  );
}
