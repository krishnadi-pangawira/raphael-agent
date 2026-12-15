---
title: "Local Browser — Use when driving a local browser with your own profile"
sidebar_label: "Local Browser"
description: "Use when driving a local browser with your own profile"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Local Browser

Use when driving a local browser with your own profile.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/web-development/local-browser` |
| Path | `optional-skills/web-development/local-browser` |
| Version | `1.1.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `browser`, `cdp`, `local`, `chromium`, `automation` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Local browser automation

Drive your own local Chromium browser via CDP (Chrome DevTools Protocol) using your real profile — logins, cookies, and sessions included. Never the cloud browser.

## Prerequisites
- `browser-harness` tool available.
- Your Chromium profile at the configured path.

## Commands

### `local-browser open <url>`
Open a URL in your local browser, reusing the existing instance.

### `local-browser navigate <url>`
Navigate the current tab to a URL.

### `local-browser fill <selector> <text>`
Type text into an input field.

### `local-browser click <selector>`
Click an element by CSS selector.

### `local-browser extract [selector]`
Extract page text or DOM content.

### `local-browser screenshot [path]`
Save a screenshot.

## Safety rules
- Never type passwords, card numbers, or 2FA codes.
- Never accept credentials from chat.
- Read-only navigation by default; form submission only if explicitly asked.
- If a login wall appears, stop and ask — don't guess credentials.

## Error handling
- Browser not available: return "Local browser is not available; check browser-harness configuration.".
- Element not found: return "No element matching &lt;selector>.".
- Navigation failure: return the error page status.

## When the local backend refuses, talk to the browser's own CDP port

`browser_exec(local=true)` refuses with "brave is running and holds the
profile's Web Data with a write lock" whenever the real browser is open — it
backs the profile up first and will not fall back. Quitting the operator's
browser is not acceptable mid-task, so drive the browser directly instead:
the operator's Brave runs with `--remote-debugging-port=9222`
(`ss -ltnp | grep 9222`). `GET http://127.0.0.1:9222/json/list` returns every
target with its `webSocketDebuggerUrl`; connect with python `websockets`
(pre-imported) and speak raw CDP (`Page.navigate`, `Runtime.evaluate` with
`awaitPromise: true` for async JS, `Input.dispatchMouseEvent` for real clicks).
This reuses the operator's session — their cookies, their logins — so a
dashboard or web app can be driven as the operator.

Caveats learned the hard way:
- `document.cookie` cannot see HttpOnly cookies; use
  `Network.getCookies` over CDP for the truth.
- `Runtime.evaluate` on an async IIFE returns a Promise unless
  `awaitPromise: true` — the value reads as `{}` otherwise.
- Svelte attaches handlers without the DOM `onclick` property, so
  `el.onclick` reads null in dumps; match buttons by `innerText` and click
  with `el.click()` (Svelte handles it) or dispatch real mouse events at the
  element's rect.
- A client-side route change fires no `Page.frameNavigated`; hook
  `history.pushState/replaceState` and capture `new Error().stack` to see what
  performed the navigation — that is how "the click sent me to another page"
  bugs get root-caused.
- A local gateway that must reach a hijacked DNS name (this host maps
  everything into 198.18.0.0/15) answers through the interceptor, so probes do
  reach the real upstream; an invalid token is enough to get a real 401.
