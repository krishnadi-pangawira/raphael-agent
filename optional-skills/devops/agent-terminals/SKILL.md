---
name: agent-terminals
description: Use when you need a persistent terminal session.
version: 1.0.0
author: Raphael
license: MIT
platforms: [linux]
metadata:
  raphael:
    tags: [terminal, tmux, persistent-session, background]
    category: devops
---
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
- Session not found: return "No agent terminal named <name>.".
- Command not found: return the shell error plainly.
