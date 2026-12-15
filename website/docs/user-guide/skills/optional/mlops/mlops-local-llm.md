---
title: "Local Llm — Run fast local LLM models on 4GB VRAM and Legion5 GPU"
sidebar_label: "Local Llm"
description: "Run fast local LLM models on 4GB VRAM and Legion5 GPU"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Local Llm

Run fast local LLM models on 4GB VRAM and Legion5 GPU.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/mlops/local-llm` |
| Path | `optional-skills/mlops/local-llm` |
| Version | `1.0.0` |
| Author | lw-xiong, Ciel, Contributors, Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `mlops`, `local-llm` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Local LLM Skill (Sub-4GB / Non-Tensor Core GPUs)

## When to Use
Use when configuring, benchmarking, or running local offline LLM inference on sub-4GB VRAM or non-Tensor Core NVIDIA GPUs (such as the GeForce GTX 1650 Ti / TU117 on host Legion5).

## Hardware Baseline (GTX 1650 Ti / TU117 / CC 7.5)
- **Constraint**: TU117 strips all hardware Tensor Cores. Marlin, FP4, and AWQ Tensor Core paths will fail or drop to slow scalar emulation.
- **Supported Path**: Packed half-precision SIMD (`__hadd2`, `__hfma2`) on CUDA cores via `llama.cpp` (`ggml-cuda`).
- **Optimal Quant**: `Q4_K_M` or `IQ3_XXS`.

## Recommended Model Setup

### 1. Primary Workhorse (100% GPU Offload)
Model: `Qwen2.5-3B-Instruct-Q4_K_M.gguf`
Features: Prompt-Lookup Decoding (PLD) for +60% throughput without VRAM cost.

```bash
llama-server \
  --model models/Qwen2.5-3B-Instruct-Q4_K_M.gguf \
  --n-gpu-layers 99 \
  --ctx-size 4096 \
  --cache-type-k q8_0 \
  --cache-type-v q8_0 \
  --batch-size 512 \
  --ubatch-size 128 \
  --threads 6 \
  --lookup-ngram-min 3 \
  --speculative-pld \
  --host 127.0.0.1 \
  --port 8080
```
- Throughput: 40–68 tokens/s
- VRAM Usage: ~2,420 MiB (leaves headroom for display server and embedding models)

### 2. Hybrid CPU-GPU Offload (7B/8B Models)
Model: `Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf`
Run pinned to physical CPU cores to eliminate SMT cache pollution:

```bash
taskset -c 0-5 llama-server \
  --model models/Meta-Llama-3.1-8B-Instruct-Q4_K_M.gguf \
  --n-gpu-layers 16 \
  --ctx-size 2048 \
  --cache-type-k q4_0 \
  --cache-type-v q4_0 \
  --batch-size 256 \
  --ubatch-size 64 \
  --threads 6 \
  --no-mmap \
  --host 127.0.0.1 \
  --port 8080
```
- Throughput: ~9.2 tokens/s (CPU memory bandwidth bound)

## Managed local runtime (`~/.raphael/runtimes/llamacpp`)

Raphael owns it directly — a systemd user unit, no supervisor, no regenerated presets:

- Unit `~/.config/systemd/user/llama-server.service`, enabled at boot. `systemctl --user restart llama-server` is the only way to apply preset changes.
- Binary from pacman `llama-cpp` (build 11429, commit d812350493) plus `ggml-vulkan`. Start with `--device Vulkan1` = GTX 1650 Ti; **Vulkan0 is the Vega iGPU and reports 8 GB of *shared* RAM** — targeting it silently costs throughput.
- Presets `~/.raphael/runtimes/llamacpp/presets.ini` are **hand-owned and never rewritten**. Aliases: `huihui-qwen3.5-2b`, `spark-4b-mini`, `spark-4b-balanced`.
- API key lives in `~/.raphael/runtimes/llamacpp/env` (`LLAMA_API_KEY`, mode 600, `EnvironmentFile=`). Missing key returns `401`. Never print the value.
- Log: `~/.raphael/runtimes/llamacpp/server.log` (unit appends there, not journald).
- **Auto-placement only** — no `--n-gpu-layers`, no `override-tensor`. llama.cpp's own auto-fit places layers correctly; hand math built for a 4 GiB card is wrong in the expensive direction (the retired estimator demanded 5.2-6.4 GiB for models that fit in 2.5).
- **64K ctx, q8_0 KV, measured 2026-10-21 on build 11429**: Huihui-Qwen3.5-2B Q5_K_M 2006 MiB resident, ~16 s cold load; Spark-X2.5-4B MINI Q4_K_S 2824 MiB, 24.3 tok/s.
- **Verify host spill with `RssAnon`, never `VmRSS`** — the mmap'd GGUF (~1.4 GB on a 2B) makes VmRSS look like a spill every time.
- **Eve-V2 8B still fails to load on build 11429** (`failed to load model`, same GGUF/engine mismatch that broke b11617). It was removed from `presets.ini`; re-add only after a re-convert or engine change.

## Port & client wiring

- `127.0.0.1:18434` is pinned in the unit's `ExecStart`. No supervisor caches it any more, so a port conflict shows up as a failed unit (`journalctl --user -u llama-server`), not a silent move to an ephemeral port.
- OpenAI surface only: `/v1/chat/completions`, `/v1/models`, `/v1/embeddings`. There are no Ollama endpoints (`/api/chat`, `/api/tags`) — a client configured for "Ollama" fails against it.
- Model ids are the **presets.ini section aliases**, not GGUF filenames. `GET /v1/models` lists every preset as `unloaded` until its first request; `unloaded` is not a failure.
- `--models-max 1 --models-autoload` keeps one model resident and swaps on demand (~7 s), so a small fast model and a bigger one share one port.
- To use it as a router fallback, register a custom OpenAI-compatible provider: base `http://127.0.0.1:18434/v1`, key from `env` — see `llm-router-operations` → `provider-catalog-and-probing`.

## Serving & API Surface

- `llama-server` exposes the **OpenAI** API: `/v1/chat/completions`, `/v1/models`, `/v1/embeddings`. It does **not** implement the Ollama API (`/api/chat`, `/api/tags`) — any client or router configured for "Ollama" will fail against it. Point OpenAI-compatible clients at `http://127.0.0.1:<port>/v1`.
- `--models-max 1 --models-autoload` serves several GGUFs from one process, loading on demand; the id in the request selects which. Keeps a small fast model and a bigger one available without a second port.
- Pass `--api-key <token>` and send `Authorization: Bearer <token>`; without it the server is open to anything that can reach the port.
- To make a local model the always-available fallback for a router, register it as a **custom OpenAI-compatible provider** — see the `llm-router-operations` skill's `provider-catalog-and-probing` reference.

## Rules of Thumb & Pitfalls
- Never use dual-model speculative decoding across PCIe on 4GB VRAM; use Prompt-Lookup Decoding (`--speculative-pld`).
- Co-locate lightweight embeddings (`ModernBERT-base`, ~298MB FP16) in GPU VRAM alongside 3B model.
- Run heavy retrieval (`bge-m3`) on Host CPU via ONNX Runtime AVX2 execution provider.
- Never run root package managers or privilege escalation (`sudo pacman` / `sudo apt`) without explicit user command confirmation.
