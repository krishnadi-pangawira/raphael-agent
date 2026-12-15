---
name: ui-skills-root
description: Use before UI-related work to select the smallest useful.
version: 1.0.0
author: Raphael (adapted from ibelick/ui-skills via sickn33/agentic-awesome-skills)
license: MIT
platforms: [linux, macos, windows]
metadata:
  raphael:
    tags: [ui, skills-root, routing, selection, cli]
    category: creative
    related_skills: []
---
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
