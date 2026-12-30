# To do

## Owner (needs you)
- [ ] Buy `redactdhq.com` (looked unregistered on 29 Dec 2026), add it in Vercel (Settings, Domains), then redeploy the API
      with the new address in `allowed_origins` (keep the old one until the domain works).
- [ ] Set `NEXT_PUBLIC_OPERATOR_NAME`, `NEXT_PUBLIC_CONTACT_EMAIL` and `NEXT_PUBLIC_GOVERNING_LAW` in Vercel and redeploy.
      The legal pages show a draft notice until then. The contact email is public.
- [ ] Turn on two-factor sign-in for GitHub, Vercel and Fly.
- [ ] Trademark search on the name before spending on advertising.
- [ ] After merging: run the "deploy API" workflow. Until then the new anonymous counts are not recorded.
- [ ] Read the counts with `fly ssh console -a redactd-api -C "python -m app.stats"`. They reset on each API deploy until
      the database moves off the machine (`DATABASE_URL`, for example a free Neon database).
- [ ] Set `NEXT_PUBLIC_SITE_URL` in Vercel once the domain works (used by the sitemap and link previews).
- [ ] Submit the sitemap in Google Search Console.
- [ ] Publish the extension: Chrome Web Store developer account (one-time fee), upload
      `apps/extension/redactd-extension.zip` (built by `npm run extension`), add screenshots and the privacy policy link.

- [ ] Test the extension's send warning by hand on ChatGPT, Claude and Gemini before publishing it.
- [ ] Watch five people use the site (`USABILITY_TEST.md`).

## Product, in suggested order
- [x] Launch basics: sitemap, robots file, link preview image, anonymous counts, feedback link.
- [x] AI round trip: paste, copy, paste the reply back, names restored, without a key file.
- [x] Review aids, page preview, screenshots and scans (beta), extension send warning (see `ROADMAP.md`).
- [ ] Pricing page: free now, Pro planned, with a way to register interest (no payments yet).
- [ ] A page per task (bank statement, CV, contract, medical note).
- [x] PDF in, redacted PDF out, with the text underneath removed.
- [x] Browser extension (built and tested; not yet in the store).

## Investigate later
- [ ] Image redaction, next steps: a real test set of scans and photos, then phone photos (`IMAGE_REDACTION.md`).
- [ ] Windows and Mac download.
