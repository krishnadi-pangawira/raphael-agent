---
title: "Local Llm Ops — Use when running local LLM models on the Legion5 GPU"
sidebar_label: "Local Llm Ops"
description: "Use when running local LLM models on the Legion5 GPU"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Local Llm Ops

Use when running local LLM models on the Legion5 GPU.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/mlops/local-llm-ops` |
| Path | `optional-skills/mlops/local-llm-ops` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `local-llm`, `gpu`, `ollama`, `inference`, `kokoro` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Local LLM operations

Run and manage local LLM models on the Legion5 GPU using the existing `local-llm` skill infrastructure. Models stay on-device; nothing is sent to external providers.

## Prerequisites
- `local-llm` skill loaded.
- Legion5 GPU with VRAM (check available memory before loading large models).

## Commands

### `local-llm list`
List available local models.

### `local-llm load <model>`
Load a model into GPU memory.

### `local-llm unload <model>`
Unload a model to free VRAM.

### `local-llm status`
Show GPU VRAM usage and loaded models.

### `local-llm run <model> <prompt>`
Run inference with a model and return the response.

## Safety rules
- Check VRAM before loading models larger than available memory.
- Unload models when done to free GPU memory.
- Never upload models or data to external services.

## Error handling
- Model not found: return "Model &lt;model> not available; run local-llm list.".
- VRAM insufficient: return "Not enough VRAM for &lt;model>; try a smaller model or unload others.".
- GPU unavailable: return "Local GPU is not available.".
