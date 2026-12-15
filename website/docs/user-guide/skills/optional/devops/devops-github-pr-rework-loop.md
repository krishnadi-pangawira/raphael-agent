---
title: "Github Pr Rework Loop — Use when a fork PR gets CHANGES_REQUESTED: rework loop"
sidebar_label: "Github Pr Rework Loop"
description: "Use when a fork PR gets CHANGES_REQUESTED: rework loop"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Github Pr Rework Loop

Use when a fork PR gets CHANGES_REQUESTED: rework loop.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/devops/github-pr-rework-loop` |
| Path | `optional-skills/devops/github-pr-rework-loop` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `github`, `fork-pr`, `ci`, `review`, `re-request`, `gofmt`, `go` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Fork PR Rework Loop

The mechanics of answering a `CHANGES_REQUESTED` review on a fork PR and
re-opening it for judgment — the gate rules themselves live in the repo's
`AGENTS.md`/PR template.

## When to use

A reviewer returned `CHANGES_REQUESTED` on your fork PR and the fix is pushed;
you need the PR back in front of a reviewer without a round trip of
"did you see the new head?".

## Procedure

1. Fetch every review body in full — `gh pr view N --json reviews --jq
   '.reviews[] | select(.state=="CHANGES_REQUESTED")'` — plus review comments.
   Numbered items in the latest review supersede earlier verdicts; answer the
   latest review, not the first.
2. Classify each item as **code** (fix + test), **docs** (claim in the
   fragment/notice/comment is wrong — correct the claim wherever it appears),
   or **owner decision** (scope, embedded secrets — keep it flagged, never
   invent an acceptance). Before escalating a governance item, look for the
   code half that dissolves it: an embedded third-party secret stops being a
   policy question once it moves into the operator's credential, so only the
   residue (scope, blast radius) is left for the owner.
3. A defect the reviewer proved with a **probe against the real path** needs a
   test against that same path. Helper-level tests do not bite: a review that
   found a broken executor lane while every helper test passed is telling you
   the tests never touched the lane. Write the executor-path test.
4. Prove each new test fails on the pre-fix head and passes on the fix; paste
   both outputs in the PR body. Cheapest proof inside the PR worktree:
   `git stash push -- <changed source files only>` — never the whole tree,
   because stashing the new test file too makes the run report
   `no tests to run` and proves nothing — then run the new tests to capture
   the failure or panic, then `git stash pop`. The base-worktree copy
   (`git worktree add -q /tmp/basewt origin/main`, copy the test files in,
   run) is the fallback when the diff touches files the tests import.
5. Work in a dedicated worktree when the shared clone sits on another branch
   or carries unrelated uncommitted work — `git worktree add <path>
   <pr-branch>` — so the PR branch neither inherits nor disturbs it.
6. Push, then `gh pr edit N --body-file` with a dated response section
   (item-by-item, with the two outputs above), and post one comment pinging
   the reviewers with the same summary.
7. Re-request review from the reviewer who consumed theirs: after a submitted
   review, `gh pr view N --json reviewRequests` no longer lists them, and a
   push alone may not re-trigger their queue. Re-add explicitly:

   ```bash
   gh api -X POST repos/O/R/pulls/N/requested_reviewers -f 'reviewers[]=login'
   ```

8. Watch `gh pr checks N` to green before claiming the rework is done; paste
   the per-job durations in the final state report.

## Rules

### A wrong-but-pushed claim in the PR body is worth correcting in place

When a review shows a PR-body claim (an alias, a verification list, an
"earlier head was green" statement) is false, fix the body itself — a stale
body is documentation debt every later reader trusts, and the diff cannot
show it.

### State unverifiable assumptions honestly in the changelog fragment

When offline work cannot settle a behavior (does the upstream rotate the
refresh token?), the fragment must say which of the possible behaviors the
code assumes and what the consequence is. Silence reads as "verified".

### A governance blocker may have a code half that dissolves it

An embedded third-party secret reads like a judgment call ("ship it or
not?") and is usually answered by removing it from the tree: take the secret
from the operator's credential instead of a constant, refuse the call when
the operator did not supply it, and pin the contract with a test. What
survives is the owner's real question — scope, blast radius — now a single
question instead of two.

### Removing a secret from the tree does not un-publish it

The value stays in the branch's earlier commits and in the review threads
that quoted it. Say so plainly in the PR and offer the history scrub as the
maintainer's call; do not force-push rewritten history onto a PR under
review, because it invalidates the SHAs the reviewers re-derived.

### A reviewer's approval delivered as a comment is not a formal approval

Reviewers often re-review in a PR comment ("approve on code side") while the
formal review state stays `CHANGES_REQUESTED`, so `reviewDecision` still
reads as requested changes. Ask for a formal review before reporting the PR
as approved.

### A credential-format change is user-visible and breaking

When the operator must paste a different field set, sweep every surface that
tells them what to paste — dashboard notice, changelog fragment, plan doc —
in the same commit, and name the new format in the PR body. A notice still
advertising the old format is a bug, not a detail.

### Tool output redacts credential-shaped strings

When a read or grep returns a masked value, do not match the literal secret
to edit around it — rewrite the file programmatically (regex over the whole
file) and verify by counting matches instead of reading the masked echo.

## Verification

Before reporting the rework submitted:

- [ ] The latest review's numbered items are each answered (code, docs, or
      explicitly owner-decision)
- [ ] Any governance item escalated to the owner is reduced to the part code
      cannot close, and its code half is implemented and tested
- [ ] Secret residue (earlier commits, review threads) stated in the PR, with
      the scrub left to the maintainer
- [ ] Each new test fails on the pre-fix head with a real payload and passes
      on the fix; both outputs pasted
- [ ] Fork remote head == local head == PR `headRefOid`
- [ ] `gh pr checks N` green (or each red job named with base-comparison proof)
- [ ] Reviewers re-requested via the API, and the PR body carries a dated
      item-by-item response
