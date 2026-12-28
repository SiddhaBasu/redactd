# Server limits and pricing plan (proposal, December 2026)

Nothing about pricing is built or published yet. Prices and third-party fees need checking before launch.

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

| | Free | Pro: $9/month or $79/year | Team: $19/user/month |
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

Break-even: fixed costs of about $97/month (server $66, Vercel Pro $20, domain about $1, code signing about $10,
unconfirmed). At a merchant-of-record fee of 5% + 50c, a $9 subscription nets about $8, so about 13 monthly
subscribers cover it (about 16 if all pay annually).

## Features, in the order to build them

| # | Feature | Size | Notes |
|---|---|---|---|
| 1 | PDF and DOCX output in the original format | Large | The biggest gap. PDF redaction must remove the underlying text, not draw over it. |
| 2 | Bulk redaction | Medium | Start in the browser with on-device models: no server cost. |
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
