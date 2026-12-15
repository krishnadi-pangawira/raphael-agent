---
name: crash-diagnosis
description: Use when a program crashes or segfaults.
version: 1.0.0
author: Raphael
license: MIT
platforms: [linux]
metadata:
  raphael:
    tags: [coredump, crash, gdb, debugging, integrity]
    category: software-development
---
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
- PID not found: return "No coredump for PID <pid>.".
- gdb fails: return the gdb error plainly.

## Examples

`crash list` → shows all recent crashes including hyprland-dialog segfaults.

`crash backtrace 185655` → runs gdb on that coredump, returns backtrace.

`crash analyze 185655` → full report: what crashed, signal, where.
