---
name: task-runtime
description: Use for multi-step work needing planning and verification.
version: 1.0.0
author: Raphael
license: MIT
platforms: [linux]
metadata:
  raphael:
    tags: [task-runtime, planning, execution, verification]
    category: autonomous-ai-agents
---
-

# Task Runtime

Plan and execute multi-step work with evidence-based completion. Each step runs a bounded action, output is captured, and completion is certified only when real tool output confirms it.

## How it works

1. **Plan** — Write the objective and acceptance criteria.
2. **Route** — Each step goes to the right tool: `terminal`, `patch`, `write_file`, `skill_manage`, `web_search`, etc.
3. **Execute** — Run the step, capture real output.
4. **Certify** — Completion is reported only when tool output confirms success. If a step fails, retry once or escalate.

## Commands

### `task-runtime plan <objective>`
Write the objective and acceptance criteria for a multi-step job.

### `task-runtime step <name> <command-or-action>`
Execute one bounded step. Captures stdout, exit code, and any errors.

### `task-runtime status`
Show current task progress: completed steps, failed steps, next step.

### `task-runtime certify`
Report completion only if all steps succeeded with real output. If any step failed, report what failed and why.

## Safety rules
- No irreversible steps without confirmation.
- Each step is bounded (timeout, working directory).
- Failed steps are retried once, then escalated with full error output.
- Never fabricate output — report what the command actually returned.

## Error handling
- Step timeout: report timeout, partial output if any.
- Command not found: return the error, don't substitute.
- Step failure: stop, report failure with error text, ask before continuing.
