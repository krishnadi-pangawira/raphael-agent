---
name: local-llm-ops
description: Use when running local LLM models on the Legion5 GPU.
version: 1.0.0
author: Raphael
license: MIT
platforms: [linux]
metadata:
  raphael:
    tags: [local-llm, gpu, ollama, inference, kokoro]
    category: mlops
---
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
- Model not found: return "Model <model> not available; run local-llm list.".
- VRAM insufficient: return "Not enough VRAM for <model>; try a smaller model or unload others.".
- GPU unavailable: return "Local GPU is not available.".
