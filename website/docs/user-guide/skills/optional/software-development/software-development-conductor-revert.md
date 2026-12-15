---
title: "Conductor Revert — Git-aware undo by logical work unit (track, phase, or task)"
sidebar_label: "Conductor Revert"
description: "Git-aware undo by logical work unit (track, phase, or task)"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Conductor Revert

Git-aware undo by logical work unit (track, phase, or task).

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/conductor-revert` |
| Path | `optional-skills/software-development/conductor-revert` |
| Version | `1.0.0` |
| Author | Raphael (adapted from community via sickn33/agentic-awesome-skills) |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `git`, `revert`, `undo`, `conductor`, `track`, `phase`, `task` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Revert Track

Revert changes by logical work unit with full git awareness. Supports reverting entire tracks, specific phases, or individual tasks.

## Use this skill when

- Needing to revert changes by logical work unit (track, phase, or task)
- Working on git revert workflows

## Do not use this skill when

- The task is unrelated to git revert
- You need a different domain or tool outside this scope

## Pre-flight Checks

1. **Verify git repository:** Run `git status` to confirm a git repo. Check for uncommitted changes.
   - If uncommitted changes exist: warn, list files, offer to stash/commit first or cancel.
2. **Verify git is clean enough to revert:** No merge in progress, no rebase in progress. If issues found, halt and explain resolution steps.

## Target Selection

**Full track:** `{trackId}`
- Example: `auth_20250115` — reverts all commits for the entire track.

**Specific phase:** `{trackId}:phase{N}`
- Example: `auth_20250115:phase2` — reverts commits for phase N and all subsequent phases.

**Specific task:** `{trackId}:task{X.Y}`
- Example: `auth_20250115:task2.3` — reverts commits for task X.Y only.

## Commit Discovery

Treat message matches as candidates, not proof. Validate track IDs as literal identifiers (no path traversal or shell interpolation), inspect full commit diffs and ancestry, and exclude unrelated/mixed commits. Merge commits need an explicitly chosen mainline; never guess `-m`. Deduplicate SHAs and detect existing reverts before executing.

**For Task Revert:**
```bash
git log --oneline --grep="{trackId}" --grep="Task {X.Y}" --all-match
git log --oneline --grep="mark task {X.Y} complete" --grep="{trackId}" --all-match
```

**For Phase Revert:** Determine task range for the phase, search for all task commits in that phase, find phase verification commit if exists, find all plan.md update commits for phase tasks, collect all matching commit SHAs in chronological order.

**For Full Track Revert:** Find ALL commits mentioning the track, find track creation commits, collect all matching commit SHAs in chronological order.

## Execution Plan Display

Before any revert operations, display the full plan with commits to revert (in reverse chronological order), files affected, and plan updates. Show a warning banner:

> This operation will create revert commits, modify files, and reset tasks to pending status. This CANNOT be easily undone without manual intervention.

**CRITICAL:** Require explicit `YES` confirmation. Do not proceed on `y`, `yes`, or enter.

## Revert Execution

Execute reverts in reverse chronological order (newest first):
```bash
git revert --no-edit <sha>
```

**HALT immediately on any merge conflict. Do not attempt automatic resolution.**

## Plan.md Updates

After successful git reverts, update plan.md: change `[x]`/`[~]` to `[ ]` for each reverted task, update metadata (decrement `tasks.completed`, update `status` and `updated` timestamp).
