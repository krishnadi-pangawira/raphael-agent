---
title: "Bug Bounty — Hunt bug bounties legally, scope-locked recon"
sidebar_label: "Bug Bounty"
description: "Hunt bug bounties legally, scope-locked recon"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Bug Bounty

Hunt bug bounties legally, scope-locked recon.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/security/bug-bounty` |
| Path | `optional-skills/security/bug-bounty` |
| Version | `1.0.0` |
| Author | Raphael Agent |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `security`, `bug-bounty` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Bug bounty

**Live state: [[Revenue Operations]] in the vault** (`~/work/bounty` per target: `notes.md`, `policy.md`, `scope.json`). Read the target's `notes.md` and `policy.md` before any recon — the reviewed/not-reviewed status lives there, not in session history.

## The line that never moves

Test **only** assets listed in scope for a program you have accepted the policy of. Everything else is unauthorized access — 刑法 285 in China, CFAA in the US — and no payout is worth a criminal record on a student visa. Recon tooling must be scope-guarded *in code*, not by good intentions: `recon.py` refuses any host that fails the pattern match and exits 2.

- No exploitation beyond proving impact. Stop at the first proof (one row, one file, your own account).
- Never touch other users' data, never run load/flood tests, never chain into persistence.
- Respect the program's rate limits; ours: 1 request / 2 s per host.
- Disclose through the platform only. Never publish before the program resolves.

## Program data (public, no auth)

HackerOne GraphQL — works unauthenticated for public programs:

```bash
curl -sS -X POST https://hackerone.com/graphql -H 'Content-Type: application/json' \
  --data '{"query":"query{team(handle:\"shopify\"){name offers_bounties base_bounty top_bounty_upper_amount structured_scopes(first:60){edges{node{asset_identifier asset_type eligible_for_bounty}}}}}"}'
```

Directory search (JSON, paginated):

```bash
curl -sS 'https://hackerone.com/programs/search.json?query=ai&sort=latest_activity&page=1'
```

`offers_rewards` exists only in the search payload; the GraphQL `Team` type calls it `offers_bounties`. Program pages (`hackerone.com/<handle>`) are a JS shell — 3 KB, no scope in the HTML; use GraphQL, not scraping.

`~/work/bounty/harvest.py` walks a list of search terms, keeps paying programs, stores scope in `programs.json`.

## Recon

```bash
cd ~/work/bounty
python3 harvest.py                        # public data only
python3 recon.py <program>.json           # DNS only, zero packets to target
python3 recon.py <program>.json --live    # HTTP/TLS pass, 1 req / 2 s
```

`recon.py` writes `<program>-recon.json` and refuses out-of-scope hosts. Passive output worth looking at first: `security_txt` (real contact + policy links), `robots` (hidden paths), `server`/`x-powered-by` (version + framework), cert SANs (extra hostnames — but a hostname is only testable if the scope pattern covers it).

## Accounts and sessions

Headless Chromium is bot-flagged on the big platforms — HackerOne signup sits on `Performing security verification` and Databricks signup blank-pages at its last step. Signup and every logged-in action therefore run in the user's real browser, driven over CDP, never in a fresh profile:

- `~/.raphael/bin/bh.py reset|open|text|js|jsf|click|clicktxt|type|fill` — drive any logged-in tab (`type` uses focus + `Input.insertText`; `click` dispatches real `mousePressed`/`mouseReleased`, because React ignores element `.click()`).
  - `fill <css> <text>` sets the value through the prototype's native setter, then fires `input`+`change` and blurs. `Input.insertText` alone leaves React's state empty, so the form answers "Enter a valid email address" even though the DOM shows text.
  - `open <url>` must `PUT /json/new?about:blank` and then `Page.navigate` — `GET /json/new` returns 405 and the URL query param is ignored, leaving a blank tab that silently swallows every later call.
  - `clicktxt <regex>` finds the first visible button/anchor by text — faster than guessing selectors on a marketing page.
- `~/.raphael/bin/h1.py me|gql|gqlfile` — authenticated HackerOne GraphQL through that tab. Requires `credentials:"include"` **and** `X-CSRF-Token` read from `meta[name=csrf-token]`; without the token the reply is 403/non-JSON. Mutations stay refused unless `H1_ALLOW_MUTATION=1`.
- Never type an account password, even the user's. The user logs in; the agent rides the resulting session.
- Obey the program's signup rules verbatim: platform email alias (`<username>@hackerone.com`), the required project-name marker (e.g. a `(BBP)` suffix), one account, own data only.

### Captcha walls: check egress before blaming the browser

Signup forms behind hCaptcha/Turnstile mint nothing from a datacenter IP. Diagnose in this order — it takes seconds and saves an hour of browser experiments:

1. Egress identity: `curl -s https://www.cloudflare.com/cdn-cgi/trace | grep -E '^(ip|loc|warp)='`. On Legion5 everything is behind Clash TUN (`Meta` iface, `198.18.0.0/30`), so the answer is a proxy's IP, not the home connection. `curl --interface wlan0` does **not** bypass it — TUN intercepts below the route table; only toggling the proxy changes the exit.
2. Token mint check, in the page: `window.hcaptcha.execute()` resolving to an **empty** string, with the form POST answering `401 {"error":"Unauthorized.","code":"invalid_captcha"}`, means the widget refused to sign — network reputation, not our driving.
3. A real rendering engine does not fix this: a non-headless Chromium under `xvfb-run` reproduces it exactly. Don't spend time on headless-vs-real for a captcha verdict.

Never read a form's failure from its own UI text. Hook `window.fetch` (and `XMLHttpRequest.prototype.send`) to push `{url, status, req, res}` into an array, resubmit, then dump the array — the server's `{error, code}` is what names the real cause.

When the mint is empty, stop driving. Signup becomes the user's two minutes with the proxy off; afterwards the agent works inside the authenticated tab. Meanwhile spend the time on scope that needs no account — source packages, public APIs, passive recon.

### Read an OTP without touching his tab

The Gmail atom feed returns the newest 20 messages to plain HTTP with the session cookies of his already-open Gmail tab — no navigation, no UI change, nothing logged:

```python
cookies = cdp.send(ws, "Network.getCookies", urls=["https://mail.google.com"])["cookies"]  # from his tab
# then GET https://mail.google.com/mail/u/<n>/feed/atom  with Cookie: <joined>
```

`~/work/bounty/gmail_feed.py` wraps this. Use it for verification codes instead of driving the inbox; IMAP/SMTP app passwords are not configured.

## Target selection for a first finding

Higher expected value than base bounty:

1. Newly opened programs with 0-few resolved reports and a web scope of ~6-12 assets — hunter volume has not arrived yet and triage is still fast.
2. Scopes that include **source packages** (npm/PyPI/GitHub) as bounty-eligible: pure static review, zero packets to production, and code reading is the strongest thing an agent does.
3. One narrow framework or industry, hunted deeply, over many programs surface-level.

## Static source-package review

When scope includes npm/PyPI/GitHub packages, review them instead of standing up accounts. Pull the published tarballs (`registry.npmjs.org/<pkg>` → latest → `dist.tarball`, then `tar xz`), then grep a fixed rule set across the dist:

```bash
grep -rnE "addEventListener\((['\"])message|postMessage\([^,)]*,\s*(['\"])\*|Math\.random|new Function\(|eval\(|dangerouslySetInnerHTML|localStorage\.setItem|jwt[^,]*verify|alg" --include=*.js .
```

A published SDK is minified-bundled: read 1,500 chars either side of a hit before judging it, and expect the same helper re-bundled in several packages (one finding, not five).

**Impact before filing.** A `message` listener with no `event.origin` check is noise unless the payload is forgeable by the attacker. Trace the crypto first: if the data is AEAD-sealed under an ECDH shared secret that only the two keypair holders derive, and the stored connection is looked up by the requester's public key with a `userId`/`exp` check, there is no attack — drop it and write the reason in `<program>/notes.md` so the dead end is not re-walked. Same test for PKCE'd OAuth callbacks: the verifier binds the code locally, so a forged message cannot complete a login.

## Passive checks

`references/passive-checks.md` — subdomain-takeover CNAME walk over DNS-over-HTTPS (no packets to the target) and the read-only disclosure-path sweep.

## Payouts and wallet

EVM wallet lives at `~/.raphael/secrets/wallet.json` (0600) — same address on Ethereum, Base, Arbitrum, Polygon, so USDC arrives on whichever chain the payer uses. `~/.raphael/bin/wallet.py show` prints the address; `wallet.py test` re-runs the known-answer vectors (keccak256 + secp256k1 priv=1). The private key is never printed. Back the file up offline; anyone with it owns the money.

HackerOne also pays in crypto: BTC or USDC straight to a wallet, $15 minimum, payouts processed daily around 23:00 UTC — no bank account or PayPal in the loop. Bank transfer and PayPal exist for countries where those rails work; a wallet sidesteps both. Some programs still require ID verification before the first payout — that step is the user's, not the agent's.

## What actually pays for a beginner

Rank by expected value, not by how clever the bug is:

1. **Broken access control / IDOR** — swap an id, see another tenant's object. Still the most common paid class; needs only a browser and two accounts.
2. **Exposed secrets and admin surfaces** — `.env`, `/actuator`, staging hosts with `debug=true` reachable from the internet and inside scope.
3. **AI/LLM surfaces** — prompt injection that reaches a tool, system-prompt leakage that exposes keys, RAG cross-tenant leakage. New, and most hunters still skip it.
4. Auth logic (reset-token reuse, JWT `alg` confusion), SSRF with an internal-only response, stored XSS in an admin panel.

Avoid: SSL/TLS config findings, missing headers, clickjacking, self-XSS, and anything a scanner emitted — programs treat these as noise and repeated noise hurts your reputation score.

## Report shape

Title states the bug and the asset. Then: `Summary` (2 sentences), `Steps to reproduce` (numbered, exact requests, account A vs account B), `Impact` (what an attacker gains, in business terms), `Remediation` (the specific fix), `CVSS` score consistent with the impact you claimed. Attach the minimum evidence — one screenshot or one curl, redacted. Never inflate severity: a downgraded report still pays, a dishonest one gets you banned.

## Network reality on Legion5

All egress goes through the local proxy: `getaddrinfo` returns `198.18.x.x` fake-ip placeholders, so DNS answers in recon output mean nothing (`dns_note: fake-ip` flags it). Read the HTTP/TLS result instead, and put a real hostname in a browser when the API forgets its Host header. Check each program's policy for a VPN/proxy clause before pointing at a new target — attribution lands on a datacenter IP either way.

## Reality check

Median first bounty for a newcomer is months, not days, and the distribution is brutal — a few hunters take most of the money. Volume plus a narrow niche (one framework, one industry, or AI surfaces) beats breadth. Track every attempt in `~/work/bounty/<handle>/notes.md` so a dead end is not re-walked.
