---
title: "Hyprland Control — Use when managing Hyprland windows, workspaces, monitors"
sidebar_label: "Hyprland Control"
description: "Use when managing Hyprland windows, workspaces, monitors"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Hyprland Control

Use when managing Hyprland windows, workspaces, monitors.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/hyprland-control` |
| Path | `optional-skills/software-development/hyprland-control` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `hyprland`, `window-management`, `desktop-control` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Hyprland control

All commands are read-only or focus/move-only — no config writes, no package updates, no Hyprland restart.

## Prerequisites
- `hyprctl` must be on PATH and Hyprland must be running (`HYPRLAND_INSTANCE_SIGNATURE` set). If Hyprland isn't running, every command returns a clear "not running" message instead of failing silently.

## Commands

### `hyprland monitors`
List all monitors with resolution, refresh rate, and active workspace.

### `hyprland activewindow`
Show the currently focused window (title, class, address, workspace, floating state).

### `hyprland workspaces`
List all workspaces with ID, name, window count, and monitor.

### `hyprland clients`
List every open window with address, class, title, workspace, floating state, and geometry.

### `hyprland version`
Show Hyprland version and build info.

### `hyprland focus <address>`
Give keyboard focus to the window at `address` (from `hyprland clients`). Safe — only changes focus, doesn't move or close anything.

### `hyprland moveworkspace <address> <workspace>`
Move the window at `address` to `workspace` (by ID or name). Safe — doesn't close or resize, just re-parents.

### `hyprland togglefloating <address>`
Toggle the window at `address` between floating and tiled. Safe — doesn't close or move across workspaces.

## Safety rules
- Never write `hyprland.conf` or any runtime config.
- Never restart or kill Hyprland.
- If `hyprctl` returns non-zero or "not running", report that plainly — don't retry or force.
- Focus/move commands require a valid window address from `hyprland clients`.

## Error handling
- Hyprland not running: return "Hyprland is not running (HYPRLAND_INSTANCE_SIGNATURE not set).".
- Invalid address: return "No window found at &lt;address>; run hyprland clients first.".
- `hyprctl` non-zero exit: return the stderr/stdout plainly.
