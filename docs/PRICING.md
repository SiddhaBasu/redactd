# Server limits and pricing plan (proposal, December 2026)

Nothing about pricing is built or published yet. Bulk redaction is built (`/bulk`) and is free while in beta. Prices and third-party fees need checking before launch.

## Server cost and capacity

Compute speed is from `bench/out/speed.md` (4 vCPU dev container; the 2 vCPU Fly machine may be slower).

| | Compute per 1M characters | Cost at $0.0904/h while busy |
|---|---:|---:|
| Standard | about 74 s | about $0.002 |
| Thorough | about 527 s | about $0.013 |

The cost that matters is the machine being awake: about $66/month if it never sleeps.

Limits now set in `apps/api/fly.toml` (they apply to anonymous and website traffic):

| Limit | Value | Why |
|---|---|---|
| Per visitor, per day | 5M units (5M Standard or about 700k Thorough characters) | One person cannot use the whole day |
| Everyone, per day | 60M units (about 1.2 h of compute) | Bounds compute under abuse |
| Largest Thorough request | 50,000 characters (about 26 s) | Stops one file holding a worker for minutes |
| Per visitor, per minute | 20 requests (unchanged) | |

Caveats:
* The daily counts live in memory, so they reset when the idle machine stops. Add Upstash Redis for a true daily cap.
* The budget guard is unchanged ($15/month cap). Steady light traffic keeps the machine awake and can still trip it.
  Suggested once real users arrive: alert $50, cap $75.
* On-device mode costs no compute, only model download bandwidth.

## Plans

| | Free | Pro: $5/month or $39/year | Team: $9/user/month |
|---|---|---|---|
| Single documents, review, restore key, removal report | yes | yes | yes |
| On-device processing | unlimited | unlimited | unlimited |
| Server processing | daily limit | higher limit | higher limit |
| Bulk: many files to one zip, same placeholder for the same person | | yes | yes |
| DOCX / PDF back in the original format | | yes | yes |
| Saved policies and custom term lists | this browser | synced | shared with the team |
| Windows desktop app | | yes | yes |
| Admin, audit log, data processing agreement | | | yes |

Privacy features stay free: they are the reason to trust the product. API access is priced by usage for developers.

For comparison, third-party listings put Redactable at $19/month for 15 documents, iDox.ai from $19/user/month and
Acrobat Pro at about $20-30/user/month. These conflict in places; check the vendors' pages.

Fixed monthly costs: about $36 for web only (Vercel Pro $20, server capped at $15, domain about $1), or about $97
with an always-on server ($66) and code signing for a Windows app (about $10, unconfirmed). A merchant of record takes
about 5% + 50c, so a $5 month nets about $4.25 and a $39 year about $3.05 a month.

| Subscribers to break even | $36/month costs | $97/month costs |
|---|---:|---:|
| Paying monthly | 9 | 23 |
| Paying yearly | 12 | 32 |

## Features, in the order to build them

| # | Feature | Size | Notes |
|---|---|---|---|
| 1 | PDF and DOCX output in the original format | Large | The biggest gap. PDF redaction must remove the underlying text, not draw over it. |
| 2 | Bulk redaction (built, free beta) | Medium | Runs in the browser by default: no processing cost. Word, PDF and Outlook still use the server. |
| 3 | Accounts (Google sign-in) and payments | Medium | Only needed for paid plans. Free use stays without sign-up. Update the privacy policy. |
| 4 | Installable web app (offline) | Small | Tests demand for desktop use cheaply. |
| 5 | Windows app | Large | Wrap the web app (e.g. Tauri) with on-device models. Needs local DOCX/PDF reading and code signing. |
| 6 | Browser extension | Medium | Redacts before text reaches ChatGPT or Claude. |
| 7 | MCP connector | Small-medium | Lets assistants call redactd. Pasted text has already reached the assistant, so it is for redacting before sharing onward. |

## Decide before charging

* **The repository is public.** Anyone can run the code, so features that run in the browser are easy to copy. Keep
  paid features in a private repository, or choose an open-source licence and charge for hosting and convenience.
* Vercel's Hobby plan does not allow commercial use.
* Use a merchant of record (e.g. Paddle) so sales tax is handled for you. One source says Lemon Squeezy is closing;
  unconfirmed.
