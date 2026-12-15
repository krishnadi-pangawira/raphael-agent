---
name: implement
description: Implement a piece of work based on a PRD or set of issues.
version: 1.0.0
author: Raphael (adapted from mattpocock/skills via sickn33/agentic-awesome-skills)
license: MIT
platforms: [linux, macos, windows]
metadata:
  raphael:
    tags: [implement, prd, issues, engineering, tdd, review, commit]
    category: software-development
    related_skills: []
---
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
