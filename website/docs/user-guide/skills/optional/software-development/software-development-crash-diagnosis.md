---
title: "Crash Diagnosis — Use when a program crashes or segfaults"
sidebar_label: "Crash Diagnosis"
description: "Use when a program crashes or segfaults"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Crash Diagnosis

Use when a program crashes or segfaults.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/crash-diagnosis` |
| Path | `optional-skills/software-development/crash-diagnosis` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `coredump`, `crash`, `gdb`, `debugging`, `integrity` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Crash diagnosis

Analyze program crashes using `coredumpctl` and `gdb`. Read-only — extracts coredumps, runs backtraces, and reports findings without modifying anything.

## Prerequisites
- `coredumpctl` and `gdb` on PATH.
- `systemd-coredump` must be capturing coredumps.

## Commands

### `crash list [limit]`
List recent coredumps (time, PID, signal, executable, corefile status).

### `crash info <pid>`
Show detailed info for one coredump: executable, signal, timestamp, coredfile path.

### `crash backtrace <pid>`
Run `gdb` batch backtrace on the coredump for PID. Returns the full backtrace plus the crashing function and signal.

### `crash analyze <pid>`
Full analysis: info + backtrace + notable frames (first non-library frame, signal, executable path).

## Safety rules
- Read-only: `coredumpctl info`, `coredumpctl dump | gdb -batch`, `gdb -ex bt`.
- Never delete coredumps unless explicitly asked.
- Never modify the crashed executable or its config.

## Error handling
- No coredumps: return "No coredumps found.".
- PID not found: return "No coredump for PID &lt;pid>.".
- gdb fails: return the gdb error plainly.

## Examples

`crash list` → shows all recent crashes including hyprland-dialog segfaults.

`crash backtrace 185655` → runs gdb on that coredump, returns backtrace.

`crash analyze 185655` → full report: what crashed, signal, where.
