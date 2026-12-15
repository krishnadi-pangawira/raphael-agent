---
name: hugging-face-cli
description: Hugging Face Hub CLI (`hf`) for downloading, uploading.
version: 1.0.0
author: Raphael (adapted from huggingface/skills via sickn33/agentic-awesome-skills)
license: Apache-2.0
platforms: [linux, macos, windows]
metadata:
  raphael:
    tags: [huggingface, hf-cli, models, datasets, hub, local-llm, download]
    category: local-llm
    related_skills: []
---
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
