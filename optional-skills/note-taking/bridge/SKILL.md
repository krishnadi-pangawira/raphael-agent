---
name: bridge
description: Compress state to a file; reload it in a new session.
version: 1.0.0
author: lw-xiong, Ciel, Contributors, Raphael
license: MIT
platforms: [linux, macos, windows]
metadata:
  raphael:
    tags: [continuity, sessions, handoff, state, slash-command]
    category: note-taking
---
-

# Bridge

`/bridge` carries the live working state across a session boundary. One file, one command, both directions: it writes the bridge when there is context to compress and reads it when a new session needs to know what happened.

## When to Use

- the user types `/bridge` — always, in any session, in any state.
- Before a long task that may outlive the context window (save early, refresh as you go).
- First turn of a new session after a death/crash/`/new`.

Don't use for: durable facts (that's memory) or reusable procedures (that's a skill). Bridge is scratch state with a shelf life measured in days.

## File

`${RAPHAEL_HOME:-$HOME/.raphael}/bridge.md` — single file, overwritten every save. Add `bridge/archive/<ts>.md` only if a bad bridge needs recovering (not worth it yet).

## Procedure — every invocation, both directions

1. **Read** the existing file, if any. Fresh session = this is the whole point. Existing session = carries forward threads you stopped tracking.
2. **Write** the merged bridge: current state as you now understand it, plus any unresolved item from the old file still live. Overwrite, never append.
3. **Reply** in ≤6 lines: where we were, step N of M, next action. Then continue working — loading a bridge is not a request to summarise the whole conversation back at the user.

Rules that make the write worth reading:

- Dense bullets, no narration, no dates-as-prose, target ≤80 lines, hard cap 120. Over that, you are journaling — cut.
- Exact paths, exact commands, exact error strings. "Fixed the config" is worthless; `config.yaml:toolset.browser.native_wayland=true` is not.
- Carry-forward: an open thread from the old bridge survives unless you can point at evidence it is resolved. Dropping it silently loses the work.
- Never write secrets (keys, passwords, tokens, card data). Write where they live.
- Name the next action as an imperative a stranger could run.
- If the loaded file is older than ~7 days, say so in one clause; the state may be worthless.

## Format

```markdown
# BRIDGE — <ISO timestamp>
session: <id/name> | model: <model> | cwd: <path>

## Goal
<one line: what the user actually wants, not the task list>

## Where we are
- step <N> of <M> — <last thing verified, with real output>

## Decisions
- <choice> — because <reason>. Do not relitigate.

## Open threads
1. <next action, imperative> — <file/cmd>

## Gotchas
- <exact error> -> <exact fix>

## Files touched
- <path> — <state: done|half|untouched>
```

Omit any empty section. Format is a floor, not a cage — but it is always compact bullets.

## Pitfalls

- Rewriting from the new session's near-empty view and losing the old file's open threads. Read first, merge, then write.
- A bridge written from memory of the conversation instead of from tool results — verify before claiming "done" in `## Where we are`.
- Treating `/bridge` as "print a summary and stop". It is a handoff, then work continues.
- Printing the bridge into chat and calling it saved. `write_file` refuses an existing file the session has not fully read, so the write silently turns into prose: read `${RAPHAEL_HOME:-$HOME/.raphael}/bridge.md` in this session first, then write, then confirm with `ls -l` (mtime must be now).
- Verifying from memory instead of disk: every line in `## Where we are` needs a command that produced it this session — `wc -l sent.jsonl`, `tail -3 wave.log`, `ps`.
- Session id from `/status` is more useful than the folder name; `/sessions` recovers a dead session if the bridge is incomplete.

## Verification

`ls -l ${RAPHAEL_HOME:-$HOME/.raphael}/bridge.md` shows the write. Read-back check: file's `## Open threads` item 1 must be runnable by a session with no other context.
