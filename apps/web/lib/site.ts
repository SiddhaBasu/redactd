// Who runs the site. Set these in Vercel (Project -> Settings -> Environment Variables) and redeploy. While any is
// missing, the legal pages show a "draft" notice.
export const OPERATOR = process.env.NEXT_PUBLIC_OPERATOR_NAME || "";
export const CONTACT = process.env.NEXT_PUBLIC_CONTACT_EMAIL || "";
export const LAW = process.env.NEXT_PUBLIC_GOVERNING_LAW || "";      // e.g. "England and Wales", "the State of New York"
export const UPDATED = "28 December 2026";
export const IS_DRAFT = !OPERATOR || !CONTACT || !LAW;
