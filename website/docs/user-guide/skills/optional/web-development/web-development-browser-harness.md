---
title: "Browser Harness — Control a real logged-in browser via CDP for clicks"
sidebar_label: "Browser Harness"
description: "Control a real logged-in browser via CDP for clicks"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Browser Harness

Control a real logged-in browser via CDP for clicks.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/web-development/browser-harness` |
| Path | `optional-skills/web-development/browser-harness` |
| Version | `0.1.13` |
| Author | Raphael (adapted from browser-use/browser-harness) |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `browser`, `cdp`, `chrome`, `automation`, `scrape`, `login-session`, `js-rendered`, `bot-protected`, `web` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Browser Harness

Control your **real logged-in Chrome** via the Chrome DevTools Protocol (CDP): click, type, navigate, read JS-rendered pages, handle bot-protected sites. Use it when a task needs interaction or your logged-in session — not for plain HTTP fetches of public content (use `curl`/your fetch tool for those).

## One-time setup (do this now)

1. **Install Chrome remote debugging.** Open Chrome, go to `chrome://inspect/#remote-debugging`, tick *"Allow remote debugging for this browser instance"*. This is the only manual step; Raphael can't do it for you.

2. **Verify the harness works:**
   ```bash
   browser-harness <<'PY'
   print(page_info())
   PY
   ```
   If it prints page info, you're ready. If not, run `browser-harness --doctor` and follow its instructions.

3. **Recording consent (optional):** `browser-harness recordings` reports the current state. Run `browser-harness recordings enable` only if you want local screenshots/traces saved on this machine; otherwise leave it disabled (default).

## How Raphael uses it

Invoke `browser-harness <<'PY'` with a Python heredoc. Helpers are pre-imported: `new_tab`, `goto_url`, `click_at_xy`, `fill_input`, `js`, `wait_for_load`, `page_info`, `cdp`, `capture_screenshot`, `list_tabs`, `switch_tab`, `current_tab`.

Key rules:
- **First navigation:** `new_tab(url)`, not `goto_url(url)`. The daemon preserves the tab across calls.
- **One tab per task/site:** reuse tabs via `list_tabs()` + `switch_tab()`. Don't leave duplicates.
- **Clicking:** use the accessibility tree (`cdp("Accessibility.getFullAXTree")["nodes"]`) to find the element, get its box center via `DOM.getBoxModel`, then `click_at_xy(x, y)`. Verify after.
- **After navigation:** call `wait_for_load()`.
- **JS rendering:** `wait_for_load()` then `js(...)` to extract text.
- **Capturing runtime JS errors (page renders empty, no build errors):** inject a collector BEFORE navigation, then navigate the CURRENT tab with `goto_url` — `new_tab` creates a different target, so a pre-injected script never runs there. Collector: `cdp('Page.addScriptToEvaluateOnNewDocument', source="window.__errs=[]; const _e=console.error.bind(console); console.error=(...a)=>{window.__errs.push(a.map(String).join(' | ')); _e(...a);}; window.addEventListener('error',e=>window.__errs.push('PAGEERR: '+e.message)); window.addEventListener('unhandledrejection',e=>window.__errs.push('REJECT: '+String(e.reason)));")`, then after `wait_for_load()` read `window.__errs` via `cdp('Runtime.evaluate', expression='JSON.stringify(window.__errs)', returnByValue=True)`. Component-level ReferenceErrors (e.g. a missing Svelte import) surface here and nowhere else.
- **Login walls:** stop and ask for passwords, MFA, consent, or ambiguous account choice. If Chrome is already signed in, SSO can proceed automatically.
- **Cloud browsers:** for concurrent tasks or bot-sensitive sites, use `browser-harness auth login` + `start_remote_daemon("name")` + `BU_NAME=name browser-harness ...`. Ask before leaving cloud browsers running; stop them after.

## What to do right now

Open Chrome, enable remote debugging at `chrome://inspect/#remote-debugging`, then run the `page_info()` check above. Once that prints, browser-harness is usable for any web task.

## Source

Adapted from [browser-use/browser-harness](https://github.com/browser-use/browser-harness) (MIT licensed).
