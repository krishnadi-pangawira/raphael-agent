# Delegating tasks to AutoClaw over CDP

AutoClaw is an Electron app. Launched with `--remote-debugging-port=9223` it
exposes a standard CDP endpoint; drive the real UI to delegate a task and read the
answer back. All selectors below were verified against AutoClaw 2.0.3 on this host.

## Readiness

1. App running with the debug port — `curl -s --max-time 3 http://127.0.0.1:9223/json/version` answers.
2. Client: `scripts/autoclaw_cdp.py` in this skill dir (needs `websocket-client`
   in Raphael's venv; the WS handshake requires `suppress_origin=True` — CDP answers
   403 to any connection carrying an Origin header).
3. A transient extra page target titled "Security verification" can appear during
   relaunch; the client ignores it by matching the main "AutoClaw" page.

## Send a prompt

The composer is a React-controlled textarea — plain `.value =` is ignored. Use the
native setter, fire an input event, then click Send:

```js
(() => {
  const ta = document.querySelector("textarea.input-textarea");
  if (!ta) return "NO_COMPOSER";            // session still loading; retry
  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, "value").set;
  setter.call(ta, "Do not use any tools. Reply with exactly: PONG-1");
  ta.dispatchEvent(new Event("input", {bubbles: true}));
  const send = [...document.querySelectorAll("button")].find(b => (b.getAttribute("aria-label") || "").trim() === "Send");
  if (!send) return "NO_SEND";
  send.click();
  return "sent";
})()
```

Scope every prompt: the app runs Full access (local reads and writes). For
extraction-only work state "Use no tools" explicitly.

## Wait for completion

Poll every 3-5s:

- Running: `document.querySelector('button[aria-label="Stop"]')` exists.
- Done: no Stop button, a `.zwork-final-answer` node exists, and its text matches
  between two reads.

The footer label "Thinking 1s" persists after the run finishes — it is not a
running indicator. The Stop button is.

## Check for an active run BEFORE sending

While a run is active the composer's Send button is replaced by the Stop button —
a delegated send into a busy thread is silently dropped (nothing is typed, no task
is created). Before every send, probe:

```js
!!document.querySelector('button[aria-label="Stop"]')  // true = a run is active
```

If active: wait for it to finish, or open a fresh thread ("New task") and send
there. Stopping someone else's run is destructive — only with the user's ok.
Tasks are durable: a killed instance relaunching resumes the interrupted run.

## Read the answer

```js
[...document.querySelectorAll(".zwork-final-answer")].pop().innerText
```

Other stable hooks:

- Your message: `.msg-user-text-bubble`
- Task list: `[data-testid="virtuoso-item-list"]`; per-task actions (Pin, Rename,
  Archive task — no Delete) behind the item's "More task actions" button
- Stop a mid-run: click `button[aria-label="Stop"]`
- Fresh thread: click `button[aria-label="New task"]` first — sending inside an
  open task continues that task's conversation

## Verified proof of the loop

On this host: prompt "Do not use any tools. Reply with exactly: PONG-1" created a
task, spent 3 credits (15,000 → 14,997), the Stop button appeared then vanished,
and `.zwork-final-answer` read back "PONG-1".

## Pitfalls

- The debug flag only takes effect on a fresh launch — kill with
  `pkill -9 -f '[A]utoClaw'` first (single-instance lock).
- A plain `pkill -f AutoClaw` also matches your own shell command line and SIGTERMs it.
- **Anything but your own launch relaunches AutoClaw without the flag.** Crash
  recovery (`zwork.desktop.shutdown.relaunch_scheduled`), the in-app update flow
  (`zwork.update.process_started`, `updatedArgument: false`), and a menu click by
  the user all re-exec the AppImage without `--remote-debugging-port`, and a peer
  launch beats yours to the single-instance lock (your launch exits 0 at once).
  After every relaunch, verify `curl -s http://127.0.0.1:9223/json/version` answers;
  if not, kill and relaunch once more. Known failure saw once: kernel boot
  `runtime_boot_failed` at step `tools.toolchain` → clean quit → auto-relaunch that
  recovers by itself.
- **A launch that lost the race is indistinguishable from success at first** — the
  process exits code 0 while another instance serves the app. Trust the port probe,
  not the launch.
- If `textarea.input-textarea` is missing, AutoClaw has not finished loading —
  wait and re-probe instead of failing the delegation.
- A busy thread has no Send button (Stop replaces it) — see the pre-send probe above.