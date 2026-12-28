import type { Metadata, Viewport } from "next";
// Fonts are bundled and served from this site (OFL-1.1): no request ever goes to a font service.
import "@fontsource/ibm-plex-mono/400.css";
import "@fontsource/ibm-plex-mono/600.css";
import "./globals.css";
import localFont from "next/font/local";
import { SiteFooter, SiteHeader } from "../components/Site";

// Latin subsets with size-matched fallbacks. Not preloaded: preloading delayed first paint by ~150 ms on slow links.
const sans = localFont({ src: "../node_modules/@fontsource-variable/source-sans-3/files/source-sans-3-latin-wght-normal.woff2", weight: "200 900", variable: "--f-sans", display: "swap", preload: false });
const serif = localFont({ src: "../node_modules/@fontsource/source-serif-4/files/source-serif-4-latin-600-normal.woff2", weight: "600", variable: "--f-serif", display: "swap", adjustFontFallback: "Times New Roman", preload: false });

export const metadata: Metadata = {
  title: "redactd — private redaction for any document",
  description: "Find and remove personal data from any document: emails, contracts, clinical notes, statements, chat logs and tickets. Review every finding. Optionally reversible.",
};
// Pages are rendered per request so Next can stamp the CSP nonce (middleware.ts) on its bootstrap scripts.
export const dynamic = "force-dynamic";
export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#0f1f3d" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${sans.variable} ${serif.variable}`}>
      <body className="flex min-h-screen flex-col antialiased">
        <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 btn">Skip to content</a>
        <SiteHeader />
        <main id="main" className="flex-1">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
