---
title: "Autoclaw Orchestration — Launch, drive, and delegate tasks to AutoClaw desktop"
sidebar_label: "Autoclaw Orchestration"
description: "Launch, drive, and delegate tasks to AutoClaw desktop"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Autoclaw Orchestration

Launch, drive, and delegate tasks to AutoClaw desktop.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/autonomous-ai-agents/autoclaw-orchestration` |
| Path | `optional-skills/autonomous-ai-agents/autoclaw-orchestration` |
| Version | `0.2.0` |
| Author | lw-xiong, Ciel, Contributors, Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `autoclaw`, `desktop`, `agent`, `orchestrate`, `cdp` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# AutoClaw Orchestration Skill

Launch, sign in, configure, update, and troubleshoot the AutoClaw desktop AI agent AppImage on Linux — and delegate tasks to the running app over CDP so it does the work.

## When to Use

- User wants to start AutoClaw after install
- First-run sign-in with Zai or Google
- Check AutoClaw process, window, or task/run state
- Update to a newer AppImage
- AutoClaw fails to launch or sign in
- User wants AutoClaw to perform a task: delegate a prompt, run a job, get an answer back

Don't use for: OpenClaw (separate product), AutoClaw mobile/web, or building AutoClaw from source.

## Prerequisites

- AutoClaw AppImage installed at `~/Applications/AutoClaw-2.0.3-x64.AppImage`
- Host is x86_64 (`uname -m` returns `x86_64`)
- Active graphical session (X11 or Wayland) — the AppImage is a GUI app
- Internet connection for sign-in and model calls
- Delegation only: `websocket-client` importable in Raphael's venv — check with `python3 -c "import websocket"`

## How to Run

Invoke through the `terminal` tool with `background=true` (shell `nohup`/`setsid` wrappers are rejected by the harness). Canonical orchestrated launch — the `--remote-debugging-port` flag is what makes task delegation possible:

```bash
~/Applications/AutoClaw-2.0.3-x64.AppImage --no-sandbox --remote-debugging-port=9223
```

## Quick Reference

- Orchestrated launch: `~/Applications/AutoClaw-2.0.3-x64.AppImage --no-sandbox --remote-debugging-port=9223`
- App menu entry: `appimagekit_049a608fbf656dd17ccc267634f7923d-AutoClaw.desktop`
- Check running: `pgrep -f AutoClaw`
- Stop: `pkill -9 -f '[A]utoClaw'` (bracket form — plain `pkill -f AutoClaw` SIGTERMs your own shell, and SIGTERM alone does not kill the Electron main process)
- CDP port check: `curl -s --max-time 3 http://127.0.0.1:9223/json/version`
- Delegate a task / read a run: see [references/cdp-delegation.md](https://github.com/NousResearch/hermes-agent/blob/main/optional-skills/autonomous-ai-agents/autoclaw-orchestration/references/cdp-delegation.md) — `python3 ~/.raphael/skills/autonomous-ai-agents/autoclaw-orchestration/scripts/autoclaw_cdp.py eval "<js>"`

## Procedure

### 1. Launch AutoClaw
Run the AppImage from the terminal. Completion: the AutoClaw window opens and the sign-in screen appears.

```bash
~/Applications/AutoClaw-2.0.3-x64.AppImage --no-sandbox --remote-debugging-port=9223
```

If nothing appears, check `pgrep -f AutoClaw` — if no process, the AppImage may lack exec permission or a display. Kill the old instance first (`pkill -9 -f '[A]utoClaw'`) when adding flags: the single-instance lock makes a second launch exit immediately.

### 2. Complete first-run onboarding
On sign-in, choose Continue with Zai or Continue with Google. Completion: the browser opens for authentication, then the desktop workspace loads with built-in skills available.

### 3. Verify the app is running
Completion: `pgrep -f AutoClaw` returns a PID, and the AutoClaw window is visible.

```bash
pgrep -f AutoClaw
```

### 4. Update AutoClaw
Download the latest x64 AppImage from `https://autoclaw.z.ai/download`, replace `~/Applications/AutoClaw-2.0.3-x64.AppImage`, set `chmod +x`, and relaunch. Completion: the new version starts without error.

### 5. Stop AutoClaw
Completion: `pgrep -f AutoClaw` returns no output.

```bash
pkill -9 -f '[A]utoClaw'
```

## Delegating Tasks (CDP)

With the debug port open, AutoClaw accepts tasks by driving its real UI — send a prompt through the composer, poll the Stop button, read the last `.zwork-final-answer`. Full selectors, poll recipe, and the verified proof run live in [references/cdp-delegation.md](https://github.com/NousResearch/hermes-agent/blob/main/optional-skills/autonomous-ai-agents/autoclaw-orchestration/references/cdp-delegation.md); the reusable client is [scripts/autoclaw_cdp.py](https://github.com/NousResearch/hermes-agent/blob/main/optional-skills/autonomous-ai-agents/autoclaw-orchestration/scripts/autoclaw_cdp.py).

## Pitfalls

- **No GUI on headless hosts:** AutoClaw is an Electron/AppImage GUI app; it will not run without X11 or Wayland.
- **Duplicate desktop entries:** AppImageLauncher auto-creates one; do not add a second `.desktop` file pointing at the same AppImage.
- **Stale process:** If the window is closed but `pgrep -f AutoClaw` still shows a PID, `pkill -9 -f '[A]utoClaw'` before relaunching.
- **`pkill -f AutoClaw` kills your own shell:** the pattern matches the wrapping shell's own command line. Always write it `pkill -9 -f '[A]utoClaw'`.
- **Relaunch loses new flags silently:** the single-instance lock makes a second launch with `--remote-debugging-port` exit at once. Kill first, then launch.
- **Each delegated run spends credits** (observed: 3 per no-tool reply) and Full-access mode can write files — scope prompts to the task.
- **Any relaunch other than yours drops the flag:** crash recovery, the in-app update flow, and a menu click by the user all re-exec the AppImage without `--remote-debugging-port`, and a peer launch wins the single-instance lock (your launch exits 0 immediately). After every relaunch, verify `curl -s http://127.0.0.1:9223/json/version` answers — if not, kill and relaunch again. Trust the port probe, never the launch exit code.
- **A busy thread has no Send button** — an active run replaces it with Stop, and a send into it is silently dropped. Probe `button[aria-label="Stop"]` before sending; wait, or open a new task.

## Verification

- `pgrep -f AutoClaw` returns a PID
- AutoClaw window is visible on the desktop
- Sign-in completes and the workspace loads with built-in skills
- Relaunch after update starts without error
- Delegation: `curl -s http://127.0.0.1:9223/json/version` answers, and a delegated no-tool prompt returns its expected reply via the last `.zwork-final-answer` with no Stop button left (verified flow: prompt "Reply with exactly: PONG-1" → reply "PONG-1")
- After any relaunch (crash recovery, update, or your own): the port probe answers and no peer instance won the lock
- Before each send: no active Stop button, or the prompt goes to a fresh "New task" thread
