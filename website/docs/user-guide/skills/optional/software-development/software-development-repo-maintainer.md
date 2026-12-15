---
title: "Repo Maintainer — Audit and repair repository hygiene across artifacts"
sidebar_label: "Repo Maintainer"
description: "Audit and repair repository hygiene across artifacts"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Repo Maintainer

Audit and repair repository hygiene across artifacts.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/repo-maintainer` |
| Path | `optional-skills/software-development/repo-maintainer` |
| Version | `1.0.0` |
| Author | Raphael (adapted from Wolfe-Jam/faf-skills via sickn33/agentic-awesome-skills) |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `repo-maintenance`, `audit`, `hygiene`, `git-health`, `code-quality`, `pre-release` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Repository Maintainer

Audit repository health, apply authorized repairs narrowly, and finish through the repository's own protected workflow. Useful for maintaining `~/.raphael`, the Obsidian vault, and any project repos Raphael works in.

## When to Use

- Maintaining, cleaning, auditing, or hardening a repository
- Pre-release health checks
- Repository cleanup (not destructive unless authorized)

## Do Not Use When

- A more specific security, database, deployment, or release skill is the dominant task
- The user wants destructive cleanup without explicit authorization

## Repository Policy Gate (Before Mutation)

1. Read root and nested `AGENTS.md`, contributor guidance, maintainer docs, and release instructions.
2. Inspect the current branch, worktree, staged files, remotes, default branch, and branch protection.
3. Discover repository-native validation, synchronization, merge, and release commands.
4. Preserve unrelated user work and generated outputs not in scope.

## Usage

### 1. Establish the Baseline

```bash
git status --short --branch
git diff --stat
git diff --cached --stat
git remote -v
git log -5 --oneline
```

### 2. Audit Independent Lanes (read-only, parallel where possible)

**Artifacts and Git hygiene**
- Untracked caches, coverage output, build output, editor files, test leftovers
- Tracked large/binary files, accidental secrets, executable-mode drift
- Stale branches, detached HEAD, staged changes, submodules, symlinks
- Do not delete or rewrite history during the audit

**Dependencies and packaging**
- Lockfile and manifest agreement
- Outdated, vulnerable, duplicate, unused, or end-of-life dependencies
- Treat scanner output as evidence to verify, not automatic permission to upgrade

**CI and release health**
- Failing, cancelled, skipped, or stale workflow runs
- Required checks, branch protection, release permissions, secret boundaries

**Documentation and metadata**
- README, changelog, version, examples, links, badges, credits
- Contribution instructions and PR templates vs current CI policy
- **Every self-reference URL resolves.** Probe them, do not read them:
  `curl -sS -o /dev/null -w '%{http_code}' <url>`. An old org name in
  `SECURITY.md` means vulnerability reports go nowhere, and a stale
  `--repo owner/name` in a documented `gh` command fails silently. Sweep all
  of them when one is wrong — README badges, site nav JSON, docs, release
  instructions.
- **Policy documents match runtime behaviour.** "No network", "never executes
  code", "writes stay inside the folder" are falsifiable claims: find the code
  that decides each one and check it. A policy that overstates is worse than a
  missing one, because it is trusted.

**Code-quality signals**
- Dead code, debug logging, commented-out code, missing tests
- Unsafe defaults, suppressed errors, credential exposure

### 3. Produce a Prioritized Decision Set

For each finding: evidence, affected paths, severity, whether safe to fix now or needs approval, and exact validation proving the repair.

### 4. Apply Authorized Repairs

#### Broken Python package import repair

When a Python package ships `core/` and `interface/` as separate top-level directories with `from ..utils...` relative imports, it imports fine from the repo root but crashes once installed (`ImportError: attempted relative import beyond top-level package`). Repair it as one package:

1. Move `core/`, `interface/`, `utils/` under a single package dir (e.g. `pycalc_pro/`).
2. Rewrite every `from ..utils` / `from ..core` / `from ..interface` relative import to `from .utils`, `from .core`, `from .interface` inside the package, or absolute `from pycalc_pro.utils...` from outside.
3. Update `pyproject.toml`:
   - `[tool.setuptools.packages.find] include = ["<package>*"]` (replaces a stale `packages = [...]` list that omitted `utils`).
   - `[project.scripts] <cmd> = "<package>.<module>:<func>"` pointing at the relocated CLI entry point.
4. Remove stale built artifacts (`dist/`, `*.egg-info`, `__pycache__`) — they trap the old broken layout.
5. Validate by importing from a clean interpreter (`PYTHONPATH=. python -c "import <package>"`) and running the entry point, not just from the repo root.

Pitfalls:

- **Phantom shared library**: a `ctypes.CDLL('./libphysics_complete.so')` bridge that falls back to nonexistent `_numpy_*` methods crashes on import when no `.so` ships. Replace with pure NumPy fallbacks honoring the same `(result, error_code)` contract callers already expect; never hardcode `HAS_CPP_EXTENSIONS = True`. Set it to `global_cpp_bridge._lib is not None` so modules take the complete Numba/Python path when no library exists.
- **GPU/C++ call-site drift**: code calls aspirational methods from the README (e.g. `get_gpu_status()`, `gpu_batch_power()`) that don't exist on the shipped accelerator (`get_accelerator_status()`, `gpu_math_power()`). Align call sites to the actual API, not the documentation's claims.
- **Version drift**: README, `pyproject.toml`, `__init__.py`, and in-interface help strings each pinned a different version. Bump them together in one commit.
- **`^` is bitwise XOR in Python**: a safe AST evaluator handling `ast.Pow` uses `**`; test assertions and docs must use `**`, not `^`.
- **Fibonacci generator off-by-one**: appending the old accumulator `a` instead of the newly computed `b` produces `[0,1,1,1,2,...]`. Append `b`.

- Smallest coherent change set
- Keep source and generated-file ownership separate
- Update tests with behavior changes; rerun targeted checks after each repair group
- Never delete data, rewrite history, rotate credentials, or upgrade across breaking versions without explicit authorization

### 5. Validate and Publish Safely

Run the repo's pre-PR suite, inspect the final diff for unrelated files/secrets, commit on a topic branch, and create a PR when the target branch is protected.

Publish proportionately. A link rename, badge bump or version-only commit is one
bare subject, no body, no narration — see `github` for the silent-push rule.
Full reasoning belongs in the body only for security fixes and behaviour
changes.

## Stop Condition

Every in-scope finding is repaired or has one exact blocker; validation passes; unrelated user work remains unchanged.

## Limitations

- Findings depend on repository-specific ownership and release policy; read local instructions first.
- Scanners can produce false positives; verify before acting.
- No authorization for destructive cleanup, branch-policy changes, protected-branch pushes, merges, or releases beyond the user's request.
