---
title: "Shellcheck Configuration — Master ShellCheck static analysis configuration and usage"
sidebar_label: "Shellcheck Configuration"
description: "Master ShellCheck static analysis configuration and usage"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Shellcheck Configuration

Master ShellCheck static analysis configuration and usage.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/shellcheck-configuration` |
| Path | `optional-skills/software-development/shellcheck-configuration` |
| Version | `1.0.0` |
| Author | Raphael (adapted from community via sickn33/agentic-awesome-skills) |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `shellcheck`, `shell-lint`, `static-analysis`, `bash`, `sh`, `code-quality` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# ShellCheck Configuration and Static Analysis

ShellCheck static analysis for shell scripts. Catches common pitfalls, enforces best practices, and integrates into CI/CD and pre-commit workflows.

## When to Use

- Analyzing existing shell scripts for issues
- Setting up linting for shell scripts
- Understanding ShellCheck error codes and warnings
- Configuring ShellCheck for specific project requirements
- Integrating ShellCheck into development workflows

## Installation

```bash
# Arch/CachyOS
sudo pacman -S shellcheck

# Verify
shellcheck --version
```

## Basic Usage

```bash
# Check a single script
shellcheck script.sh

# Check all shell scripts in a project
find . -type f -name "*.sh" -print0 | xargs -0 shellcheck

# Specify target shell
shellcheck --shell=bash script.sh
shellcheck --shell=sh script.sh

# GCC format for CI parsing
shellcheck --format=gcc script.sh
```

## Common Warnings and Fixes

| Code | Meaning | Fix |
|------|---------|-----|
| SC2086 | Unquoted expansions split/glob | `"${items[@]}"` for arrays, quote scalars |
| SC2181 | Check exit code directly | `if command; then` instead of `$? -eq 0` |
| SC2015 | `a && b || c` runs c when b fails | Use if/else |
| SC2016 | Expressions don't expand in single quotes | Use double quotes |
| SC2206 | `array=( $items )` splits/globs | Construct array deliberately or use mapfile |
| SC3010 | `[[ ... ]]` not POSIX sh | Use `[ ... ]` or case |

## .shellcheckrc Example

```
shell=bash
enable=avoid-nullary-conditions,require-variable-braces
disable=SC1091
```

## Pre-commit Hook Example

```bash
#!/bin/bash
set -e
git diff --cached --name-only | grep '\.sh$' | while read -r script; do
  shellcheck "$script" || exit 1
done
```

## Safety

- ShellCheck is read-only static analysis; it never modifies files.
- Suppress warnings narrowly with a recorded reason, never globally.
- Verify `shellcheck --version` matches your environment before relying on specific diagnostic codes.
