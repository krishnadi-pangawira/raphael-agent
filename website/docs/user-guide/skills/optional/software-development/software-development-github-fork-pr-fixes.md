---
title: "Github Fork Pr Fixes — Use when a fork PR fails CI or gets change requests"
sidebar_label: "Github Fork Pr Fixes"
description: "Use when a fork PR fails CI or gets change requests"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Github Fork Pr Fixes

Use when a fork PR fails CI or gets change requests.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/github-fork-pr-fixes` |
| Path | `optional-skills/software-development/github-fork-pr-fixes` |
| Version | `1.1.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `github`, `fork-pr`, `ci`, `clippy`, `gofmt`, `stacked-pr`, `rebase`, `git` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Fork PR CI Fixes

Rules for repairing a fork PR whose CI is red or whose review returned
`CHANGES_REQUESTED`, without turning one fix into ten.

## When to use

`gh pr checks` reports failures, a maintainer returns `CHANGES_REQUESTED`, or a
stacked PR series cannot merge because an intermediate commit does not compile.

## Procedure

1. Fetch the review body in full: `gh pr view N --json reviews --jq '.reviews[] |
   select(.state=="CHANGES_REQUESTED")'`. Decisions live in threads, not titles.
   Address the maintainer's own numbered items, in their order.
2. Classify each failing job as **ours** or **environmental** before touching
   code (verification below).
3. Fix, verify locally, then push and CI-block (approval gate) as the repo's
   own rules demand.

## Rules

### A stacked PR whose intermediate commit cannot compile must be folded

If a commit changes a *core-layer* signature and a later commit updates its only
callers, the lower PR's tree never builds, so its CI can never go green and it
can never merge first. Splitting there is wrong by construction, not unlucky.
Fold the pair into one PR (`git merge --squash` the later head onto the earlier
one, resolving conflicts with `--ours`, then one commit). Say in the fragment why
the fold happened — a later reader will otherwise try to split it again.

### Prove a new test tests the fix

A test that passes on the pre-fix base proves nothing. Run it on the base first:

```bash
git worktree add -q /tmp/base <pre-fix-commit>
cp path/to/new_test.go /tmp/base/path/to/
cd /tmp/base && go test -run NewTest ./pkg/   # must FAIL, and the failure
cd /tmp/base && go test -run NewTest ./pkg/   # must show the plaintext/real payload
```

Then run it on the fix and require PASS. Report both outputs in the PR body.

### CI builds the MERGE commit, so verify the merge

GitHub's `pull_request` trigger checks out `refs/pull/N/merge` — your head
**merged into the base branch**, not your branch alone. A caller you never
touched, added upstream after you branched, can break the merge while your branch
is green. Reproduce the real thing locally before claiming a PR is fixed:

```bash
git worktree add -q /tmp/mt origin/main
cd /tmp/mt && git merge --no-edit <pr-head>
go build ./... && go vet ./...      # vet compiles test files; build does not
```

Green merge + red CI means the collision is upstream's, not yours: re-run or
re-anchor rather than inventing a code change.

### A `git checkout --` after a green check re-verifies nothing

Running `gofmt -w`/`golangci-lint fix`, then later `git checkout -- <file>` to
discard a *different* stray edit, silently restores the **unfixed** file. A green
`gofmt -l` taken before that checkout is stale the moment the checkout lands.
Re-run the formatter check **after** every checkout or stash pop that touches the
file, and verify the published blob, not just the worktree:

```bash
git show <branch>:path/to/file > /tmp/chk.go && gofmt -l /tmp/chk.go   # must be empty
```

Prefer `git stash push -- <pathspec>` over a bare `git checkout --` when you only
mean to protect one file: the checkout destroys the fix along with the stray edit.

### One package near CI's whole-suite timeout is not your regression

Before blaming your diff for a `-timeout` alarm, measure the same package on a
**pristine base worktree** and compare wall-clock:

```bash
git worktree add -q /tmp/base origin/main
cd /tmp/base && mkdir -p web/dist
time go test -race -count=1 -timeout 20m ./pkg/that/was/running
```

Identical duration and identical failure on base and branch = the budget is
structurally marginal (the CI comment usually says so, e.g. "this package alone
takes ~50s un-raced"). Report it with both numbers.

### A mid-run upstream commit produces a stale red CI

A base that is momentarily self-inconsistent — an upstream commit that adds a
caller of a signature another upstream commit just changed — turns your PR red
through no fault of your code. Confirm the base has since become consistent
(merge it locally and re-run the named test), then report the collision instead of
"fixing" a failure whose root cause is an upstream commit you did not write.

### `go build` does not compile test files

A broken `_test.go` caller is invisible to `go build ./...`. Pair it with
`go vet ./...` or `go test` over every package that *consumes* the changed API,
not only the packages you edited. A green `go build` gate is how a red PR ships.

### Classify gofmt/errcheck dirt against origin/main, not your branch's parent

Upstream trees routinely carry pre-existing dirt that a ratcheted linter
(`--new-from-rev`, `gofmt`, `errcheck` with `tests: false` exclusions) ignores.
Decide per file by comparing **origin/main's copy** with yours:

```bash
T=$(mktemp -d)
for f in $(git diff --name-only origin/main HEAD -- '*.go'); do
  git show origin/main:$f > $T/b.go 2>/dev/null || continue
  bd=$(gofmt -l $T/b.go 2>/dev/null | grep -c .)
  od=$(gofmt -d $f 2>/dev/null | grep -cE '^(@@|\+|-)')
  if [ "$od" -gt 0 ]; then [ "$bd" -gt 0 ] && echo "baseline $f" || echo "OURS $f"; fi
done
rm -rf $T
```

`gofmt -l` on a **pipe is broken** — it needs a real file, so
`git show X:file | gofmt -l` always answers "clean" and silently hides dirt.
Write to a temp file first. Fix only the `OURS` lines; reformatting baseline dirt
inflates the diff and upstream owns it.

### Prove an environmental test failure on a pristine base worktree

For a job that fails on embedded assets, DNS, or reserved-range networking, run
the same test in a worktree of plain `origin/main` and compare output byte for
byte:

```bash
git worktree add -q /tmp/basewt origin/main
cp -a web/dist /tmp/basewt/web/       # give the base the same assets
cd /tmp/basewt && go test -run <the failing test> ./pkg/
git worktree remove --force /tmp/basewt
```

Identical failure there = environmental. Name it in the PR body with the output;
never chase it.

### `rebase --onto` with an empty range silently drops commits

`git rebase --onto <newbase> <branch-tip> <branch>` replays only
`<branch-tip>..<branch>`. When they are equal, the range is empty and the branch
moves to the new base **without its own commit**. Use `git cherry-pick <sha>`
when replaying a single commit onto a rebuilt base. Lost commits survive in the
object store (and on the fork remote) until GC, so nothing is unrecoverable —
but check `git log -1` on the branch after every rebase.

### Test mergeability without a worktree

```bash
git merge-tree --write-tree origin/main <branch> >/dev/null && echo clean || echo conflict
```

Exit 0 means a clean 3-way merge. Cheap enough to re-run every time `origin/main`
advances, which on an active repo is several commits a day. Re-anchor the whole
series before asking for review again.

### A hung push is usually DNS, not auth

`git push` that hangs, or `ssh -T git@github.com` that says
`Connection to 198.18.0.7 port 22 timed out`, means the resolver has mapped the
forge into a reserved range. Confirm and pin, user-local:

```bash
getent hosts github.com                       # 198.18.x.x = hijacked
timeout 30 curl -sS -H 'accept: application/dns-json' \
  'https://1.1.1.1/dns-query?name=github.com&type=A'   # real A record

# in ~/.ssh/config (user-local, no root):
Host github.com
  HostName <real-ip>
```

Back up `~/.ssh/config` first and note that the IP rotates. When killing a stuck
push, `pkill -f 'git push'` matches its own shell command line and SIGTERMs the
command — use a bracket pattern (`'git[- ]push'`) or kill by PID.

### Stale background jobs report stale trees

A long-running gate started before a rebase answers about the *pre-rebase* tree.
Before treating a later report as new information, confirm which commit it
measured. Verify the **pushed** commit directly when a delayed job contradicts a
verification you already ran.

## Verification

Before reporting a PR fixed, confirm with fresh reads, never memory:

- [ ] The new/changed test fails on the pre-fix base with a real payload and passes on the fix
- [ ] Local gate covers the MERGE (`git merge origin/main` worktree), not only your tree
- [ ] `go build ./...` AND `go vet ./...` both pass — vet is what compiles tests
- [ ] Formatter check re-run **after** any `git checkout --` / stash pop, on the published blob
- [ ] gofmt/errcheck dirt classified per file against `origin/main`, and only the `OURS` ones fixed
- [ ] `git merge-tree --write-tree origin/main <branch>` exits 0 for every branch in the series
- [ ] Fork remote head == local head == PR `headRefOid`, for every PR touched
- [ ] Any environmental test failure is demonstrated on a pristine base worktree
- [ ] The review's numbered items are each answered in the PR body

## Out of scope

This skill does not decide whether a maintainer's parity/gate waiver is
warranted. When a review says "ask the owner to lift the gate explicitly,"
that is a decision for the PR author, not for the fixer.
