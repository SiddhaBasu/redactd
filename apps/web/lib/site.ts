// Who runs the site. Set these in Vercel (Project -> Settings -> Environment Variables) and redeploy. While any is
// missing, the legal pages show a "draft" notice.
export const OPERATOR = process.env.NEXT_PUBLIC_OPERATOR_NAME || "";
export const CONTACT = process.env.NEXT_PUBLIC_CONTACT_EMAIL || "";
export const LAW = process.env.NEXT_PUBLIC_GOVERNING_LAW || "";      // e.g. "England and Wales", "the State of New York"
export const UPDATED = "29 December 2026";
export const IS_DRAFT = !OPERATOR || !CONTACT || !LAW;

/** The public address, used by the sitemap and link previews. Set NEXT_PUBLIC_SITE_URL once the domain is connected. */
export const SITE_URL = (process.env.NEXT_PUBLIC_SITE_URL || (process.env.VERCEL_PROJECT_PRODUCTION_URL ? `https://${process.env.VERCEL_PROJECT_PRODUCTION_URL}` : "http://localhost:3000")).replace(/\/$/, "");
export const REPO_URL = "https://github.com/SiddhaBasu/redactd";
export const FEEDBACK_URL = CONTACT ? `mailto:${CONTACT}?subject=redactd%20feedback` : `${REPO_URL}/issues/new?title=Feedback&body=Please%20do%20not%20paste%20real%20documents%20or%20personal%20details%3A%20this%20page%20is%20public.`;
