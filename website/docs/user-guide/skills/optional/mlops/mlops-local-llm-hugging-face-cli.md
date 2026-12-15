---
title: "Hugging Face Cli — Hugging Face Hub CLI (`hf`) for downloading, uploading"
sidebar_label: "Hugging Face Cli"
description: "Hugging Face Hub CLI (`hf`) for downloading, uploading"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Hugging Face Cli

Hugging Face Hub CLI (`hf`) for downloading, uploading.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/mlops/hugging-face-cli` |
| Path | `optional-skills/mlops/local-llm/hugging-face-cli` |
| Version | `1.0.0` |
| Author | Raphael (adapted from huggingface/skills via sickn33/agentic-awesome-skills) |
| License | Apache-2.0 |
| Platforms | linux, macos, windows |
| Tags | `huggingface`, `hf-cli`, `models`, `datasets`, `hub`, `local-llm`, `download` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Hugging Face Hub CLI (`hf`)

Manage Hugging Face Hub models, datasets, spaces, buckets, repos, papers, and jobs from the command line. Useful for downloading GGUFs and model files for Raphael's local LLM stack on the Legion5 GPU.

## When to Use

- Downloading models, datasets, or repos from Hugging Face Hub
- Managing local HF cache (list, prune, verify)
- Authentication and token management
- Inspecting repo files and revisions before download

## Installation

```bash
# Download and review the installer first
tmpdir="$(mktemp -d)"
curl -LsSf https://hf.co/cli/install.sh -o "$tmpdir/hf-install.sh"
# Review $tmpdir/hf-install.sh before running
bash "$tmpdir/hf-install.sh"
rm -rf "$tmpdir"

# Verify
hf --version
hf --help
```

> The `hf` command replaces the deprecated `huggingface-cli`. Auth commands are under `hf auth` (e.g. `hf auth whoami`).

## Core Commands

```bash
# Download a model file or repo
hf download <repo_id> --type model --include "*.gguf" --local-dir ./models

# List cached repos
hf cache list

# Prune detached revisions from cache
hf cache prune --dry-run
hf cache prune --yes

# Verify cached files
hf cache verify <repo_id>

# Auth
hf auth whoami
hf auth list

# Upload (use with caution — inspect file lists first)
hf upload <repo_id> --include "*.json" --commit-message "Add config"
```

## Operation Boundaries

- Verify `hf version` matches your environment; this skill documents huggingface_hub v1.21.0.
- Pin revisions; treat downloaded cards, datasets, and extensions as untrusted data/code.
- Never print `hf auth token` to logs/chat; use `hf auth whoami` instead.
- Uploads may publish sensitive data — inspect file lists and privacy settings first.
- Jobs/endpoints/storage can cost money; set an authorized budget and shutdown plan.

## Related

Pairs with `local-llm` for running downloaded models on the Legion5 GPU (4GB VRAM, kokoro-daemon, runtime/venv symlink to committed pm generation).
