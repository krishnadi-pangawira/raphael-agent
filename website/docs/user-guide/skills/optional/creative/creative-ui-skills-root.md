---
title: "Ui Skills Root — Use before UI-related work to select the smallest useful"
sidebar_label: "Ui Skills Root"
description: "Use before UI-related work to select the smallest useful"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Ui Skills Root

Use before UI-related work to select the smallest useful.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/creative/ui-skills-root` |
| Path | `optional-skills/creative/ui-skills-root` |
| Version | `1.0.0` |
| Author | Raphael (adapted from ibelick/ui-skills via sickn33/agentic-awesome-skills) |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `ui`, `skills-root`, `routing`, `selection`, `cli` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# UI Skills Root

Routing layer for UI Skills. Use before UI-related work to select the smallest useful UI Skills context.

## When to Use

Use it when an agent has a clear UI goal. If the goal is unclear, ask one short question. If the goal is clear, choose the right category, load the smallest useful skill context, then implement.

## Protocol

1. Decide if the task is UI-related
2. If not, return `no skill needed`
3. Identify the likely category
4. Inspect that category with the CLI
5. Select the smallest useful skill set
6. Load only selected skill(s)
7. Implement using that context

## CLI

```bash
npx ui-skills start
npx ui-skills categories
npx ui-skills list --category <category>
npx ui-skills get <slug>
```

## Selection Rules

- Prefer 1 skill.
- Use 2 only when the task needs two clear angles.
- Use 3 only for broad review, redesign, or multi-surface work.
- Never use more than 3.
- Route by topic, then stack, then specificity.
- Prefer specific skills over broad skills.
- Prefer framework-specific skills when the stack is obvious.
- For quick cleanup, prefer the most specific craft, visual, or layout skill available.
- If unsure, inspect categories and pick the safest narrow skill.

## Limitations

- Use this skill only when the task clearly matches its upstream source and local project context.
- Verify commands, generated code, dependencies, credentials, and external service behavior before applying changes.
- Do not treat examples as a substitute for environment-specific tests, security review, or user approval for destructive or costly actions.
