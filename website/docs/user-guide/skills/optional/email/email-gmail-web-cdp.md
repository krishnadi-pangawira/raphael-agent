---
title: "Gmail Web Cdp — Send email from the user's Gmail via browser CDP"
sidebar_label: "Gmail Web Cdp"
description: "Send email from the user's Gmail via browser CDP"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Gmail Web Cdp

Send email from the user's Gmail via browser CDP.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/email/gmail-web-cdp` |
| Path | `optional-skills/email/gmail-web-cdp` |
| Version | `1.0.1` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `email`, `gmail`, `cdp`, `browser`, `outreach` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Gmail web sending over CDP

## When to Use

- Sending outreach/cold mail from the agent's own Gmail (`raphaelofficework@gmail.com`)
- The API path is rate-limited (AgentMail ramp) or there is no SMTP app password
- Any task needing mail sent from the account already logged into the user's browser

Use when the API path is blocked (rate limits, no SMTP app password) and mail must go out from a Gmail account already logged in inside the user's browser.

Script: `scripts/gmail_send.py` — compose, guard, send, ledger, pace.

## Rules that make it work

- **Attach to the running browser, never launch one.** Brave on this host reads `~/.config/brave-flags.conf` and always listens on `127.0.0.1:9222`; the local-profile backend fails with a Web Data write lock while the user has the browser open. `browser_exec(local=true)` cannot be used here — go straight to CDP with `websocket-client` (`/usr/bin/python3` has it).
- **Scope the Send click to the compose dialog.** A bare `div[aria-label^="Send"]` also matches Gmail's *Send feedback to Google* widget, so the click lands on a feedback dialog instead of sending. Select inside `div[role="dialog"]` and exclude `feedback|support|comment`.
- **Assert the account before composing.** The Google-account chip `a[aria-label*="Google Account"]` must contain the intended address; abort otherwise. Sending from the wrong identity is unrecoverable.
- **Dedupe against the ledger, not against the page.** Recipients already in `sent.jsonl` are skipped; a send is only appended after the compose closes or a `Message sent` toast appears.
- **Poll for the send result.** Gmail closes the compose 1–3 s after the click; a fixed `sleep(2.5)` plus a one-shot DOM check reports false failures for mails that did go out, and a false failure invites a duplicate resend.
- **Pace it.** 35–70 s random gap per message; 20+ mails in a few minutes looks like a script to Gmail.
- Never type a password, never complete a login, never send from a private account the user owns — only the agent's own mailbox.

## Usage

```bash
/usr/bin/python3 scripts/gmail_send.py --dry          # list pending recipients
/usr/bin/python3 scripts/gmail_send.py --send 5       # send up to 5, paced
/usr/bin/python3 scripts/gmail_send.py --sent         # ledger summary
```

Env overrides: `GMAIL_REQUIRED` (identity guard), `CAMPAIGN` (json path), `SENT_LEDGER`. Entry shape: `{"to", "subject", "body"}`.
