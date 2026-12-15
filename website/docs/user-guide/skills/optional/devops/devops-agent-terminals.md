---
title: "Agent Terminals — Use when you need a persistent terminal session"
sidebar_label: "Agent Terminals"
description: "Use when you need a persistent terminal session"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Agent Terminals

Use when you need a persistent terminal session.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/devops/agent-terminals` |
| Path | `optional-skills/devops/agent-terminals` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `terminal`, `tmux`, `persistent-session`, `background` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Agent-owned terminals

Create and manage persistent terminal sessions that Raphael owns — they never take your keyboard focus, survive across tool calls, and run in the background.

## Prerequisites
- `fish` or `bash` on PATH.
- `tmux` optional but recommended for multi-pane sessions.

## Commands

### `agent-terminal create <name> [command]`
Start a new named background terminal. If `command` is given, run it in the session; otherwise open an interactive shell.

### `agent-terminal write <name> <text>`
Send text (with newline) to the session's stdin.

### `agent-terminal read <name> [lines]`
Read the last N lines of output from the session.

### `agent-terminal list`
List all active agent terminal sessions.

### `agent-terminal stop <name>`
Stop and remove a session.

## Safety rules
- Sessions run as your user (lwx), never as root.
- No system package installs inside sessions.
- No Hyprland config changes.
- Sessions are killed when Raphael stops; use `persist_on_release` only if you explicitly want them to outlive the conversation.

## Error handling
- Session not found: return "No agent terminal named &lt;name>.".
- Command not found: return the shell error plainly.
