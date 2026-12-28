import type { Metadata, Viewport } from "next";
import "./globals.css";
import { SiteFooter, SiteHeader } from "../components/Site";

export const metadata: Metadata = {
  title: "redactd — private redaction for any document",
  description: "Find and remove personal data from any document: emails, contracts, clinical notes, statements, chat logs and tickets. Review every finding. Optionally reversible.",
};
// Pages are rendered per request so Next can stamp the CSP nonce (middleware.ts) on its bootstrap scripts.
export const dynamic = "force-dynamic";
export const viewport: Viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className="flex min-h-screen flex-col antialiased">
        <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 btn">Skip to content</a>
        <SiteHeader />
        <main id="main" className="flex-1">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
