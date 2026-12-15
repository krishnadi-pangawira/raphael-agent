---
title: "Implement — Implement a piece of work based on a PRD or set of issues"
sidebar_label: "Implement"
description: "Implement a piece of work based on a PRD or set of issues"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Implement

Implement a piece of work based on a PRD or set of issues.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/implement` |
| Path | `optional-skills/software-development/implement` |
| Version | `1.0.0` |
| Author | Raphael (adapted from mattpocock/skills via sickn33/agentic-awesome-skills) |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `implement`, `prd`, `issues`, `engineering`, `tdd`, `review`, `commit` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Implement

Implement a piece of work based on a PRD or set of issues.

## When to Use

Use this skill when you need to implement work described by a PRD or set of issues.

## Procedure

1. Read the PRD or issues carefully. Clarify goals, constraints, and required inputs before writing code.
2. Implement the work described. Use the project's actual test workflow at pre-agreed seams; `/tdd` is an upstream command, not a promised available host tool. Preserve the attached plan and existing todos.
3. Run typechecking regularly, single test files regularly, and the full test suite once at the end.
4. Review the net diff and actual verification evidence. Use `/review` only when available; otherwise perform the review directly.
5. Commit only the authorized scope on a topic branch following repository policy; inspect staged files and preserve unrelated work. Do not commit to a protected default branch or publish merely because implementation was requested.

## Example

**User request:**
> Implement a piece of work based on a PRD or set of issues.

## Limitations

- Use this skill only when the task clearly matches its upstream source and local project context.
- Verify commands, generated code, dependencies, credentials, and external service behavior before applying changes.
- Do not treat examples as a substitute for environment-specific tests, security review, or user approval for destructive or costly actions.
