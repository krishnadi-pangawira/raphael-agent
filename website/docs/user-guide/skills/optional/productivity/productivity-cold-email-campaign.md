---
title: "Cold Email Campaign — Cold email waves: send, dedupe ledger, check replies"
sidebar_label: "Cold Email Campaign"
description: "Cold email waves: send, dedupe ledger, check replies"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Cold Email Campaign

Cold email waves: send, dedupe ledger, check replies.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/productivity/cold-email-campaign` |
| Path | `optional-skills/productivity/cold-email-campaign` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `email`, `outreach`, `campaign`, `cold-email` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Cold Email Outreach Campaign

## When to Use

- Sending waves of cold outreach emails to a prospect domain list
- Managing sending rate limits across multiple backends (AgentMail ramp, Gmail)
- Deduplicating against a sent ledger so no address is emailed twice
- Checking for replies across AgentMail and Gmail inboxes after a wave

Don't use for: one-off transactional email, or inbox triage of existing threads (use `email-inbox-triage` instead).

## Procedure

### 1. Build the campaign from unsent prospects

1. Load `sent.jsonl`; build the done set of all `to` addresses already contacted.
2. Load `skip-domains.txt`; exclude those domains entirely.
3. For each unsent domain, generate one role-based address, trying roles in order:
   `info`, `hello`, `sales`, `contact`, `support`, `shop`, `orders`, `enquiries`.
4. Enforce one address per domain.
5. Emit campaign JSON with fields `to`, `subject`, `body`.

### 2. Apply hard guards before any send

Reject any entry that fails. Do not send blocked entries.

- Body: 50–125 words. Count words before the signature (split on `

Alexander`).
- Subject: ≤ 7 words.
- No `http` anywhere in the body.
- Opt-out line present: `stop` must appear in the body (case-insensitive).
- Subject must not contain spam triggers: `free`, `urgent`, `act now`, `guarantee`.

### 3. Send via AgentMail REST API (primary)

- Endpoint: `https://api.agentmail.to/v0/inboxes/{INBOX}/messages/send`
- Payload: `{"to": [to], "subject": subject, "text": body}`
- Auth: `Authorization: Bearer $AGENTMAIL_API_KEY`
- Use stdlib `urllib` — do **not** use the `agentmail` CLI (`inboxes messages send` times out at 60s+).
- Pace: 60–120s random gap between sends.
- Log each success to `sent.jsonl` as JSONL: `{"to", "subject", "at", "via": "agentmail"}`.
- Stop at `HTTP 429 Recipient limit exceeded` — the daily ramp cap (~10/day). Do not retry immediately. Resume after the daily reset (~24h).

### 4. Fall back to Gmail Web CDP (secondary)

- When AgentMail is capped, use the `gmail-web-cdp` skill to send from `raphaelofficework@gmail.com`.
- Same hard guards and dedupe rules apply.
- Pace: 75–150s gap between sends.
- Log to `sent.jsonl` with `via: gmail-web`.

### 5. Check for replies

- AgentMail: `GET https://api.agentmail.to/v0/inboxes/{INBOX}/messages`; filter out messages whose `labels` contain `sent`. Only `message.received` counts as a reply.
- Gmail: search inbox for the campaign subject; check Sent folder for bounces.
- Zero replies is a normal early state — do not treat it as failure.

### 6. Dedupe and resume

- Before every run, rebuild the done set from `sent.jsonl`; skip already-contacted addresses.
- The sender script must skip duplicates automatically — never rely on manual checking.
- Resume after a cap reset sends only remaining entries.

## Pitfalls

- AgentMail daily ramp caps ~10 recipients/day. `HTTP 429 Recipient limit exceeded` is the cap signal — stop, do not retry, resume tomorrow after reset.
- `browser_exec(local=true)` with `use_real_profile: true` fails with a Web Data write lock while Brave is running. Kill Brave (`pkill -9 brave`) first, then retry.
- Gmail CDP extraction of subject/sender from `tr.zE` rows returns empty innerText — do not parse campaign subjects from row text; open messages individually to read content.
- Dedupe against `sent.jsonl`, not against the Gmail Sent page or AgentMail inbox — neither is authoritative for what this campaign sent.
- Never send from a private Gmail address the user owns; only the agent mailbox (`raphaelofficework@gmail.com` / `raphaelofficework@agentmail.to`).

## Verification

- [ ] Campaign entries pass all hard guards before any send fires
- [ ] Each send is logged to `sent.jsonl` with a `via` field
- [ ] AgentMail cap (`HTTP 429`) triggers a stop, not a retry loop
- [ ] Reply check covers both AgentMail API and Gmail inbox
- [ ] Resume after cap reset only sends remaining (deduped) entries

## Support

- `scripts/send_campaign_agentmail.py` — send campaign JSON via AgentMail REST API (stdlib only, guards + dedupe)
- `scripts/gen_campaign.py` — generate campaign from unsent domains (role-based addresses, one per domain)
- See `agentmail` skill for AgentMail account setup and API key
- See `gmail-web-cdp` skill for Gmail Web CDP fallback
