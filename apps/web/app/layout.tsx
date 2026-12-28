import type { Metadata, Viewport } from "next";
// Fonts are bundled and served from this site (OFL-1.1): no request ever goes to a font service.
import "@fontsource/source-sans-3/400.css";
import "@fontsource/source-sans-3/500.css";
import "@fontsource/source-sans-3/600.css";
import "@fontsource/source-sans-3/700.css";
import "@fontsource/source-serif-4/600.css";
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/600.css";
import "./globals.css";
import { SiteFooter, SiteHeader } from "../components/Site";

export const metadata: Metadata = {
  title: "redactd — private redaction for any document",
  description: "Find and remove personal data from any document: emails, contracts, clinical notes, statements, chat logs and tickets. Review every finding. Optionally reversible.",
};
// Pages are rendered per request so Next can stamp the CSP nonce (middleware.ts) on its bootstrap scripts.
export const dynamic = "force-dynamic";
export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#0f1f3d" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="flex min-h-screen flex-col antialiased">
        <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 btn">Skip to content</a>
        <SiteHeader />
        <main id="main" className="flex-1">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
