---
title: "Clean Code Guard — Review generated or changed production code with Clean"
sidebar_label: "Clean Code Guard"
description: "Review generated or changed production code with Clean"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Clean Code Guard

Review generated or changed production code with Clean.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/clean-code-guard` |
| Path | `optional-skills/software-development/clean-code-guard` |
| Version | `1.0.0` |
| Author | Raphael (adapted from amElnagdy/guard-skills via sickn33/agentic-awesome-skills) |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `clean-code`, `code-review`, `solid`, `dry`, `kiss`, `yagni`, `ai-failure-modes`, `guard`, `comment-conventions` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# clean-code-guard

Review generated or changed production code before it ships. Apply Clean Code, SOLID, DRY, KISS, YAGNI, and an LLM-specific failure-mode layer as a guard pass after every implementation pass — re-run before delivery after each edit.

## When to Use

- Reviewing generated or changed code before it ships
- Reactively after an agent writes, edits, or refactors production code — especially after a first implementation pass
- Re-run the guard pass before delivery after each edit

## Compatibility

Portable instruction skill. Requires no MCP server, network access, API key, shell command, local executable, or bundled script. Does not replace project linters, formatters, type checkers, or test runners — use those for mechanical verification; this skill covers the judgement layer.

## Three modes

**Guard-pass mode** (recommended): after code has been generated, edited, refactored, or fixed, check the diff/target files against the Always-applied imperatives below. Fix violations before presenting, committing, or merging.

**Live mode** (explicit): invoked before a risky code edit — apply the same imperatives while writing, then run the Self-check before delivery checklist.

**Review mode** (triggered by review/audit/critique/rate): walk the review checklist against target files and produce a structured findings report. Do not edit code in review mode unless asked.

## Reference files (read when a rule needs its reasoning)

- references/naming-and-functions.md — names, function size, parameters, command/query separation
- references/comments-and-formatting.md — when to comment, when to delete, matching neighbor style, and the Better Comments intent-tagging convention
- references/solid.md — SRP, OCP, LSP, ISP, DIP with detection smells
- references/dry-kiss-yagni.md — knowledge vs code duplication, Sandi Metz's re-inline rule, McCabe complexity, Fowler's YAGNI cost categories
- references/ai-failure-modes.md — 15 systematic ways LLMs produce bad code. Read first if you are an AI agent.
- references/review-checklist.md — structured walk-through for review mode
- references/sources.md — central bibliography for source URLs

## Always-applied imperatives

### Functions and names

1. **Names reveal intent.** Never use `data`, `data2`, `result`, `result_final`, `item`, `temp`, `value`, `obj`, `info`, `helper`, `manager`, `utils`, or `handle_*`/`process_*`/`do_*` without a qualifier. A name must answer why it exists and what it does.
2. **Functions stay small.** Target ≤20 lines, one level of abstraction, one thing. If you can extract a function with a name that doesn't restate the body, the parent was doing more than one thing.
3. **Four arguments is the hard ceiling.** At five, stop and introduce a request/config object (record, struct, DTO). Never use boolean flag arguments — split into two functions instead.
4. **No output arguments.** A function either returns a value (query) or has a side effect (command). Never both. Command names use verbs; query names use nouns or getter-style names.

### Comments and structure

5. **Comments explain *why*, never *what*.** Delete any comment that paraphrases the line below it. Delete step-number scaffolding comments. Delete commented-out code — version control exists.
6. **Match the file's existing style.** Read the file you're editing and at least one neighbor before writing.

7. **Tag implementation comments by intent.** Every non-docstring comment inside a function body must open with a Better Comments tag placed immediately after the comment delimiter, one space after the delimiter: `!` for alerts/warnings and security boundaries, `?` for reviewer questions and ambiguous assumptions, `TODO:` for backlog items with scope and success criteria, `*` for architectural rationale ("why", not "what"), `//` for deprecated code marked for removal. Delete any comment that restates the line below it — tags are for risk, uncertainty, debt, and intent only. Full convention: references/comments-and-formatting.md

## Scaling a repo-wide comment pass

A whole-repository tag rehaul is thousands of mechanical edits, and doing it by hand in the main thread exhausts the context before the work is done. Split it by directory, not by rule:

1. Count the work first — `grep -rn "^\s*//" crates --include=*.rs | wc -l` per crate — and partition so each worker gets a bounded, exclusive set of files.
2. One subagent per partition. Every worker's context must repeat the full convention; they share no memory of the parent conversation.
3. Give every worker the same hard constraints: doc comments (`///`, `//!`) untouched; no `rustfmt`; no non-comment line changed; preserve indentation exactly; skip already-tagged comments.
4. Verify centrally afterwards, never from a worker's self-report: `git diff --stat`, then diff with whitespace-only and comment-only filters to prove no code line moved, then `cargo test --workspace`.

Why exclusive partitions matter: two workers editing one file race on the write and the later one silently reverts the earlier one's tags.

## Success criteria

Code-writing tasks avoid the listed failure modes; code-review tasks produce prioritized findings with concrete evidence; refactors preserve behavior unless the user explicitly asks for a behavior change. Silent for conceptual, CI, git workflow, prose, data analysis, and test-running tasks.
