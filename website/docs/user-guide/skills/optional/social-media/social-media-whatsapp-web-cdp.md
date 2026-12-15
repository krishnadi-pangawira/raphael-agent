---
title: "Whatsapp Web Cdp — Use when driving WhatsApp Web in the user's browser via CDP"
sidebar_label: "Whatsapp Web Cdp"
description: "Use when driving WhatsApp Web in the user's browser via CDP"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Whatsapp Web Cdp

Use when driving WhatsApp Web in the user's browser via CDP.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/social-media/whatsapp-web-cdp` |
| Path | `optional-skills/social-media/whatsapp-web-cdp` |
| Version | `1.0.0` |
| Author | Hermes Agent |
| License | MIT |
| Platforms | linux |
| Tags | `social-media`, `whatsapp-web-cdp` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

## When to Use

- Any request to send a WhatsApp message / message a contact or group via WhatsApp Web ("send X to Y on WhatsApp", "message the group Z")
- Opening/reading WhatsApp Web chats from the user's browser

Drive WhatsApp Web inside the **user's real browser** over Chrome DevTools Protocol — so login/session state and the visible window belong to them, and messages genuinely go out from their account.

Drive WhatsApp Web inside the **user's real browser** over Chrome DevTools Protocol — so login/session state and the visible window belong to them, and messages genuinely go out from their account.

## Launch — flags stick for every launch method

**`/usr/sbin/brave` on this host reads `~/.config/brave-flags.conf`** and appends every non-comment line to every launch — app menu, terminal, any launcher. The flags are already set:

```
# ~/.config/brave-flags.conf
--remote-debugging-port=9222
--remote-allow-origins='*'
```

So plain `brave` (or the app-menu icon) always brings CDP up on 127.0.0.1:9222. If CDP is down, a **stale non-flag instance is holding the profile**: `pkill -9 -f brave-bin/brave` (not pkill of the launcher pid — that just exits the hand-off), then relaunch plain `brave`. Flags in the fish `brave` function are belt-and-suspenders on top of brave-flags.conf.

No dedicated `--user-data-dir` needed — the user's default profile stays logged in across restarts.

Install the client once: `pip install websocket-client`.

## Core CDP helper (reusable pattern)

```python
import json, urllib.request, websocket, time
targets = json.load(urllib.request.urlopen("http://localhost:9222/json"))
wa = next((t for t in targets if t["type"]=="page" and "whatsapp" in t.get("url","")), None)
ws = websocket.create_connection(wa["webSocketDebuggerUrl"], timeout=30, max_size=None, suppress_origin=True)
_id=[0]
def cmd(method, params=None):
    _id[0]+=1
    ws.send(json.dumps({"id":_id[0],"method":method,"params":params or {}}))
    while True:
        r=json.loads(ws.recv())
        if r.get("id")==_id[0]: return r.get("result",{})
def ev(expr):
    r=cmd("Runtime.evaluate",{"expression":expr,"returnByValue":True})
    res=r.get("result",{})
    return res.get("value") if "value" in res else res
```

## Login check

```python
ev("!!document.querySelector('#pane-side')")   # True = logged in
```

If the QR screen shows (`document.body.innerText` contains "Scan to log in"), **stop and ask the user to scan it** — never try to complete their login yourself.

## Finding a chat / group

WhatsApp's new DOM uses no `[role="listitem"]`. This works:

```python
ev("(function(){var s=Array.from(document.querySelectorAll('#pane-side span[title]')).find(function(s){return s.title.includes('NAME')}); return s?s.title:'not found'})()")
```

Get the row's client rect, then click via **CDP mouse events at the center** (a bare `el.click()` misses WhatsApp's delegated handlers):

```python
r = ev("(function(){var s=Array.from(document.querySelectorAll('#pane-side span[title]')).find(function(s){return s.title.includes('NAME')}); var el=s.closest('[role=\"listitem\"]')||s.parentElement.parentElement; var b=el.getBoundingClientRect(); return [b.x,b.y,b.width,b.height]})()")
x, y = int(r[0]+r[2]/2), int(r[1]+r[3]/2)
cmd("Input.dispatchMouseEvent", {"type":"mouseMoved","x":x,"y":y})
cmd("Input.dispatchMouseEvent", {"type":"mousePressed","x":x,"y":y,"button":"left","clickCount":1})
cmd("Input.dispatchMouseEvent", {"type":"mouseReleased","x":x,"y":y,"button":"left","clickCount":1})
time.sleep(2)
```

Confirm the chat opened: `ev("document.querySelector('#main header')?.innerText?.slice(0,80)")`.

## MANDATORY target guard (never skip)

Before typing ANY message, **assert the open chat is the intended target** — a mis-click leaves the previously-open chat active and sends to the wrong person. Three defenses:

1. **scrollIntoView** the row first (it may be off-screen; a click at a stale rect hits whatever chat was already open):
```python
ev("(function(){var s=Array.from(document.querySelectorAll('#pane-side span[title]')).find(function(s){return s.title==='NAME'}); s.scrollIntoView({block:'center'})})()")
```
2. **Verify what's under the click point** before clicking:
```python
ev("(function(){var e=document.elementFromPoint(%d,%d); return e?.innerText?.slice(0,40)||e?.closest('span')?.title})()" % (x,y))
```
3. **Assert the header matches the target before typing** — abort if not:
```python
hdr = ev("document.querySelector('#main header')?.innerText?.split('\\n')[0]")
assert hdr == "NAME", f"WRONG CHAT OPEN: {hdr}"
```

If the header doesn't match after the click, STOP — re-click the row and re-check; never proceed on a mismatch.

## Sending a message

```python
cmd("Runtime.evaluate", {"expression":"document.querySelector('[contenteditable=\"true\"]').focus()"})
cmd("Input.insertText", {"text":"your message"})
time.sleep(0.5)
sent = ev("(function(){var b=document.querySelector('[data-testid=\"send\"]'); if(b){b.click();return 'clicked'} return 'no btn'})()")
```

- The editor is `[contenteditable="true"]` (usually `data-tab="10"`).
- After sending, the editor clears — that's the expected success signal.
- `Input.insertText` (not per-char `Input.dispatchKeyEvent`) registers reliably in the contenteditable.

## Verifying send — pitfalls

**Do NOT conclude failure from `.message-out`.** In practice, a message confirmed sent by the user rendered **no `.message-out` node and no delivery-tick icons** (`[data-icon="msg-check"]` etc. were all absent) — WhatsApp's current DOM simply didn't expose the outgoing bubble under those selectors, even though the message arrived. The editor clearing plus the user's confirmation is the real proof.

Reliable checks:
0. **Poll, don't glance.** Loop up to ~10 s for the success signal (editor empties, bubble appears); a single check a couple of seconds after the click reports false failures, and the retry then double-sends to the same chat.
1. Editor is empty after clicking send (strong signal).
2. `[data-pre-plain-text]` list — read the last few entries to see the chat's recent messages (note: incoming messages also appear here, so match on direction before claiming a failure).

When verification is ambiguous: **ask the user to confirm** rather than reporting a false failure or a false success.

## Mentioning someone in a group chat

`Input.insertText` and raw key events type text but **never trigger the mention popup** — and the popup itself has **no `role="listbox"/"option"` ARIA attributes**. The working technique:

1. Type `@Name` with `Input.insertText` (char by char works; the text lands as plain text)
2. Find the popup entry — it's a `BUTTON` with no role attr whose text is exactly the member's name, rendered just above the editor (~700,857 area). Discover it generically:
```python
ev("""(function(){
  var out=[];
  document.querySelectorAll('body *').forEach(function(e){
    var t=(e.innerText||'').trim();
    var r=e.getBoundingClientRect();
    if(t==='NAME' && r.width>30 && r.width<400 && r.height<60) out.push([r.x|0,r.y|0,r.width|0,r.height|0]);
  });
  return out[0]||null;
})()""")
```
3. **Click the BUTTON via CDP mouse events at its center** — a real mention chip is inserted (`data-app-text-template="...@lid"` span in the editor)
4. Caret to end (`selectNodeContents` + `collapse(false)`), then `Input.insertText` the message body, then click send

**Verify the chip**: `ev("document.querySelector('[contenteditable=\"true\"]').innerHTML")` must contain `data-app-text-template` — plain `@Name` text (no chip) does NOT notify anyone. Watch for **text doubling** if earlier attempts left residue — hard-reset with 40x Backspace key events before retrying; `innerHTML=''` alone re-renders the old text.

## Safety

- Never type passwords, 2FA codes, or secrets; never complete the user's login yourself.
- Only send to the exact chat the user named; confirm the open chat's header before typing.
- This drives the user's real account — every send is irreversible.
