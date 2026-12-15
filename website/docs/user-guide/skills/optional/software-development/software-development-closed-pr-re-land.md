---
title: "Closed Pr Re Land — Use when re-landing a closed stale fork PR"
sidebar_label: "Closed Pr Re Land"
description: "Use when re-landing a closed stale fork PR"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Closed Pr Re Land

Use when re-landing a closed stale fork PR.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/closed-pr-re-land` |
| Path | `optional-skills/software-development/closed-pr-re-land` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `9router-go`, `github`, `re-land`, `e2e`, `cherry-pick`, `credit` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Re-landing a closed, stale fork PR

For when a PR is closed while behind main / CI-red and the work is still
wanted. Companions: `9router-go-feature-pr-open` (opening the PR),
`9router-go-pr-review-fixes` (worktrees, CI), `9router-go-e2e-button-proof`
(the live gate).

## When to Use

The PR you must carry forward was closed or abandoned while stale, and the
user wants the work landed from your own fork with credit to its author.

## Cherry-pick onto fresh main, resolve toward the NEW signatures

```bash
git fetch origin refs/pull/N/head:refs/raphael-review/prN
git worktree add ../<wt> -b <branch> origin/main
git cherry-pick <base>..refs/raphael-review/prN   # resolve conflicts
```

A branch hundreds of commits behind conflicts where main changed a
signature — usually `ctx` threading added to repo calls. Resolve by taking
main's signature and keeping the branch's logic, then `git add` the resolved
files and `cherry-pick --continue` (an abandoned pick leaves everything
staged and HEAD still on the base — the branch "looks" done but has no
commits). Also grep the branch's test files for the old signatures; `go vet
./...` compiles them and is the cheapest full check.

Fix the red-lint finding from the closed PR's review thread while you are in
the file (dropped `_ =` on an error return is the usual one).

## Re-run the conflict status yourself; a review saying "resolved" can be stale

A review comment on the closed PR may claim the merge conflict is gone (or
still present) against a main tip that has since moved. Never quote it — run
`git merge-tree --write-tree origin/main <pr-head>` yourself and let its exit
code decide. Cherry-pick conflict markers can also be pure adjacency (two
features anchored on the same line): resolve those by keeping BOTH sides, not
by picking one.

## Re-key the re-landed helper onto main's new dispatch seam

When main replaced the branch's call (`executor.Get(provider)`) with a wrapper
that adds dispatch logic (`executorFor(provider, connData)` for custom-JSON
nodes), the re-landed fallback must call the WRAPPER first, then layer its
fallback beneath it — reusing the raw lookup silently drops the feature that
landed in between. Grep every non-test call site of the symbol you touch on
the new base before resolving; there may be more dispatch sites than the
closed PR edited.

## The break probe needs the branch tip AND the current test

A scratch worktree for the before/after proof must be cut from the branch
tip (`git worktree add --detach ../probe <head>`), not from the pre-pick base
— a worktree of the base carries none of the code under test and the probe
passes vacuously. Rebuild `web/dist` in the probe (a `cp -al` of the fix
build embeds the fixed bundle and the probe lies). Copy the current test
file into the probe after every test edit: the test is the instrument, not
the code under test.

`if false && (...)` fails the rolldown build; comment the lines out instead.

## Credit travels in the message, body, and fragment

No public email on most maintainers, so a `Co-authored-by` trailer cannot be
resolved — credit with text instead: the PR title or body carrying
"re-land of #N (authored by @user)", the commit body, and a credit line at
the top of the `.changes/` fragment. The fragment is renamed to the NEW PR
number in the follow-up push.

Squash the re-land into ONE commit authored by the fork owner when the user
requires commits only from their GitHub account: `git reset --soft
origin/main`, then commit with the account's GitHub noreply address
(`131765086+lw-xiong@users.noreply.github.com`). A cherry-pick keeps the
original author otherwise. Credit stays in text (title/body/commit body), the
commit author is the account.

Fold the lint fix and the conflict resolution INTO the squashed commit — a
loose worktree change left between two pushes ships a branch that differs
from what you verified.

## Modal-close is not list-reflect

A dashboard modal closes when its POST resolves; the list endpoint can still
answer from the pre-write state. Assertions that read a row right after the
modal closes race — poll the list endpoint until the row appears (bounded,
~10s) instead of reading one snapshot.

## The add-modal empty state only exists without rows

Provider pages render the Add Connection button inside the
`tabConnections.length === 0` branch. A test that seeds one row first cannot
find that button: drive the add path on a provider id with no rows, and the
edit path on the seeded one.

## Why

Re-lands carry someone else's review history; the value added is making the
stale branch mergeable and pinning what it shipped with a live gate.
