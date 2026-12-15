---
name: git-history-scrub
description: Remove a reference from every git commit, tag, and branch.
version: 0.1.0
author: Raphael
license: MIT
platforms: [linux, macos]
metadata:
  raphael:
    tags: [git, history, rewrite, filter-branch, scrub, references]
    category: software-development
    related_skills: []
---
-

# Git History Scrub

Remove a name, URL, company, or reference string from every commit, tag, and branch in a git repository. Rewrites history — all commit hashes change. Force-push required afterward.

## When to Use

- A vendor name, personal name, company, or URL must be removed from all history, not just the current tree.
- Commit messages and file contents both carry the reference.
- Tags and remote branches also carry the reference.

Don't use for: removing secrets (rotate them instead), removing a single file from history, or cleaning only the working tree.

## Prerequisites

- A backup branch before rewriting.
- `git filter-branch` available (built into git).
- Remote write access with force-push permission.
- Working tree clean or stashed.

## Procedure

1. Create a backup branch: `git branch backup-before-scrub`. Completion: `git branch` lists it.
2. Rewrite commit messages: `git filter-branch -f --msg-filter '<script>' --tag-name-filter cat -- --all`. Completion: `git log --all --oneline -i --grep="<reference>"` returns nothing.
3. Rewrite file contents: `git filter-branch -f --tree-filter 'find . -type f -exec sed -i -e "s|<old>|<new>|g" {} +' -- --all`. Completion: `git grep -i -l "<reference>" HEAD` returns nothing.
4. Delete refs/original backups: `git for-each-ref --format='%(refname)' refs/original/ | while read ref; do git update-ref -d "$ref"; done`. Completion: `git for-each-ref refs/original/` returns nothing.
5. Expire reflog and gc: `git reflog expire --expire=now --all && git gc --prune=now --aggressive`.
6. Force-push all branches: `git push origin --force --all`.
7. Force-push all tags: `git push origin --force --tags`.
8. Verify zero references remain: both `git grep -i -l "<reference>" HEAD` and `git log --all --oneline -i --grep="<reference>"` empty.

## Pitfalls

- sed is case-sensitive: `s|ragtux||g` misses `RAGTUX` and `Scoria`. Replace each casing explicitly.
- refs/original/ keeps old objects: without step 4, the reference survives in the object database even after force-push.
- Tags are not pushed by `--all`: tags need a separate `--force --tags` push.
- GPG signatures are stripped from tags: signed tags become unsigned.
- Large repos time out on push: use a long timeout (600s) and push branches before tags.
- Commit hashes change: external references to old hashes break. Confirm with the user before force-pushing.

## Verification

- `git grep -i -l "<reference>" HEAD` returns no files.
- `git log --all --oneline -i --grep="<reference>"` returns no commits.
- `git ls-remote origin <branch>` matches `git rev-parse <branch>` for every branch.
- `git ls-remote origin --tags` matches local tag hashes for every tag.

## Related

- `github` skill covers `gh` CLI workflows after the scrub is pushed.
