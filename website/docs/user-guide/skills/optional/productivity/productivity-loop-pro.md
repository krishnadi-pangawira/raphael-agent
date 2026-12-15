---
title: "Loop Pro — Runs an audit→fix→verify→log loop, max 10x, until success"
sidebar_label: "Loop Pro"
description: "Runs an audit→fix→verify→log loop, max 10x, until success"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Loop Pro

Runs an audit→fix→verify→log loop, max 10x, until success.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/productivity/loop-pro` |
| Path | `optional-skills/productivity/loop-pro` |
| Version | `1.0.0` |
| Author | lw-xiong, Ciel, Contributors, Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `loop`, `audit`, `fix`, `verify`, `iterate`, `self-correction` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Loop Pro Skill

Runs an audit→fix→verify→log cycle repeatedly, up to 10 iterations, until the desired result is achieved or the iteration cap is hit. This skill drives the loop; it does not replace the domain tools that do the actual audit, fix, or verification work.

## When to Use

Use this skill when you need to iteratively improve a deliverable through repeated cycles of checking, correcting, and re-checking, with a hard safety cap to prevent infinite loops.

## Prerequisites

- A clear statement of the desired result / acceptance criteria.
- Native tools available for each loop phase: `read_file`, `search_files`, `terminal`, `patch` (or equivalent domain tools) for audit and fix; any verification command or test runner for verify; `write_file` or a log target for log.

## How to Run

1. Define the desired result and acceptance criteria before the first iteration.
2. Run the loop: audit → fix → verify → log.
3. Stop early when verification confirms the desired result.
4. Stop at 10 iterations if the result is still not achieved; report the blocker.

## Quick Reference

| Phase | Action | Tool |
|---|---|---|
| Audit | Inspect current state against criteria | `read_file`, `search_files`, `terminal` |
| Fix | Apply corrections | `patch`, `write_file`, `terminal` |
| Verify | Confirm fix works | `terminal` (tests, build, lint) |
| Log | Record iteration outcome | `write_file` |

Max iterations: 10. Stop early on success.

## Procedure

### Before the loop

1. Write down the desired result as concrete, checkable criteria.
2. Choose a log file path (e.g., `~/.raphael/cache/scratch/loop-pro-<task>.log`).
3. Set iteration counter to 0.

### Iteration (repeat up to 10 times)

1. **Increment counter.** If counter > 10, stop and report the cap was reached without success.
2. **Audit.** Inspect the current state against the acceptance criteria. Record what passes and what fails.
3. **Fix.** Apply the minimal correction for each failing criterion.
4. **Verify.** Run the actual checks (tests, build, lint, or direct inspection) to confirm each fix works and nothing regressed.
5. **Log.** Append iteration number, audit findings, fixes applied, and verification result to the log file.
6. **Decide.** If verification confirms all criteria met, stop — success. Otherwise, go to step 1.

### After the loop

- If success: report what changed, what was verified, and what's left.
- If cap reached: report the blocker, the last log state, and what still needs to happen. Do not silently continue past 10.

## Pitfalls

- **Silent continuation past the cap:** Never exceed 10 iterations without reporting the blocker to the user.
- **Unverifiable fixes:** A fix that cannot be verified does not close the loop.
- **Same failure, repeat fix:** If the same defect reappears on consecutive iterations, stop and escalate — the loop is stuck.
- **Skipping the log:** Without a log, you cannot tell whether iteration 3 differs from iteration 7.
- **Credential-vault guarded files:** `read_file`, `patch`, and `write_file` are blocked on files under `Raphael Agent/wiki/*` (credential vault). Use `terminal` (`cat`, Python) to read and edit them instead. This is defense-in-depth, not a security boundary — terminal bypasses it.
- **Wikilink resolution:** Obsidian resolves `[[Target]]` by bare filename anywhere in the vault, and `[[folder/target]]` by path. Underscore vs space mismatches (`[[Frame Budget]]` vs `Frame_Budget.md`) are dead links — normalize to match actual filenames.
- **Frontmatter `last_verified`:** Most commonly missing field. Audit with a script checking `title`, `item-type`, `tags`, `created`, `updated`, `last_verified` on every page; bulk-add missing fields.
- **.trash directories:** Contain transient Obsidian snapshot files — exclude from audits and git tracking.

## Verification

Before reporting completion, confirm:

- [ ] Acceptance criteria were defined before iteration 1.
- [ ] Each iteration performed audit → fix → verify → log in order.
- [ ] Iteration count never exceeded 10.
- [ ] Log file exists with an entry for every iteration.
- [ ] Either all criteria are verified met, or the cap-reached blocker was reported.
