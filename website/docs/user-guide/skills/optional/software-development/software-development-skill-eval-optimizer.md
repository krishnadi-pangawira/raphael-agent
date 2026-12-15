---
title: "Skill Eval Optimizer — Benchmark and optimize skill triggers against test prompts"
sidebar_label: "Skill Eval Optimizer"
description: "Benchmark and optimize skill triggers against test prompts"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Skill Eval Optimizer

Benchmark and optimize skill triggers against test prompts.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/skill-eval-optimizer` |
| Path | `optional-skills/software-development/skill-eval-optimizer` |
| Version | `0.2.0` |
| Author | lw-xiong, Ciel, Contributors, Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `software-development`, `skill-eval-optimizer` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Skill Evaluation & Trigger Optimization

Measures whether skill descriptions trigger correctly: positive prompts load the skill, adjacent/negative prompts do not. Two tools: a structural validator and an A/B trigger-eval runner producing precision/recall/F1. Modeled on Anthropic `skill-creator`'s empirical optimization loop (with-skill vs baseline, description trigger-tuning).

The trigger eval uses a BM25-style lexical scorer over all installed skill descriptions — stdlib only, no LLM calls, deterministic, repeatable. It approximates (not replaces) model-side triggering; use it as a regression baseline when tuning `description:` fields.

## When to Use
- A newly authored skill's description needs trigger validation before deployment.
- After editing a `description:` field — re-run to catch regressions (drift toward false positives/negatives).
- Comparing candidate descriptions: edit frontmatter, re-run, compare F1.

Don't use for: in-repo skill authoring standards (`hermes-agent-skill-authoring` covers those).

## 1. Structural validation (pre-deployment)

```bash
python3 ~/.raphael/skills/software-development/skill-eval-optimizer/scripts/validate_skill.py <skill-dir>
```

Checks: frontmatter boundaries, `name`/`description` present, description ≤ 60 chars (the system-prompt index truncates at 57 + "..."; the trigger must be self-contained in that window).

## 2. Trigger evaluation (A/B against prompts)

Test cases live in `evals.json` next to the runner (copy the format for other skills):

```json
[{"prompt": "...", "expected_skill": "skill-name", "should_load": true}]
```

- **Positive case** (`should_load: true`): the named skill must be the top match for the prompt.
- **Negative case** (`should_load: false`): the named skill must NOT trigger — this catches over-broad descriptions that steal triggers from sibling skills.

Run:

```bash
python3 ~/.raphael/skills/software-development/skill-eval-optimizer/scripts/run_trigger_eval.py \
  --evals ~/.raphael/skills/software-development/skill-eval-optimizer/scripts/evals.json \
  [--skills-dir ~/.raphael/skills] [--threshold 0.10] [--top-k 1] [--verbose]
```

Output: per-skill precision/recall/F1, overall metrics, and a misfire list (`FN` = missed trigger → description too narrow; `FP` = stolen trigger → description too broad).

## 3. Optimization workflow

1. Write positive prompts as things a user would *actually say* (paraphrase, don't reuse description words — otherwise the test just measures self-match).
2. Write negative prompts from sibling skills' domains — the cases where a misfire costs the most.
3. Run the eval; record the F1 baseline.
4. Rewrite `description:` (keep ≤ 60 chars) toward: capability words users say, not implementation words.
5. Re-run. Iterate until misfires = 0. If precision and recall trade off, prefer precision — a stolen trigger is worse than a missed one (the model can still succeed without the skill; a wrong skill load pollutes context).

## Pitfalls
- Lexical scoring can't see synonyms (no embeddings by design — `[[Lazy Engineering]]`). A "should_load: true" case with zero token overlap will fail even if a model would trigger correctly; rephrase the prompt with realistic vocabulary rather than gaming the description.
- `--threshold` too low → everything triggers; too high → nothing does. 0.10 is a sane default for BM25 over short descriptions; tune once, keep fixed.
- Scores depend on the *whole* installed skill set (IDF weights change as skills are added), so re-run the full eval after installing/removing skills.
