---
title: "Graph Core Replica — Use when rebuilding a three.js WebGL centre visual"
sidebar_label: "Graph Core Replica"
description: "Use when rebuilding a three.js WebGL centre visual"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Graph Core Replica

Use when rebuilding a three.js WebGL centre visual.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/graph-core-replica` |
| Path | `optional-skills/software-development/graph-core-replica` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `threejs`, `webgl`, `glsl`, `animation`, `hud`, `replica` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Rebuilding a three.js centre visual

The full recipe for the HUD's animated core — 2,200 linked nodes, additive blending,
GLSL colour, bloom, one CSS variable tying the 3D and the DOM together — is in
[references/graph-core.md](https://github.com/NousResearch/hermes-agent/blob/main/optional-skills/software-development/graph-core-replica/references/graph-core.md). Load it before writing any of this code.

## When to Use

Rendering, restyling, porting, or performance-fixing an animated 3D centre visual: a node
cloud, a starfield/galaxy, a bloom glow, or anything driven by a `mode` (idle/working/
listening/speaking/error) plus a voice level.

## The five rules that decide whether it works

1. **Build the scene once; read props through refs.** `useEffect(..., [])` with
   `modeRef.current = mode` on each render. Props in the deps rebuild 2,200 nodes and a
   bloom pass on every mode change, and the stutter is visible.
2. **Speed-integrate the clock — never `t*speed`.** `simT += dt*speed`; multiplying wall
   clock by a lerping speed snaps the whole scene on a mode flip.
3. **Clamp `dt`** (`Math.min(t-lastT, 0.1)`) or a background tab jumps the simulation.
4. **`depthWrite:false` + additive blending everywhere**, or overlaps sort wrong and the
   cloud goes muddy. The white-core mix goes *after* the shimmer mix or the core picks up
   the shimmer hue.
5. **One CSS variable couples 3D and DOM.** `document.documentElement.style.setProperty('--accent-h', deg)`
   each frame, written from the same hue the shaders sample. Skip it and the chrome drifts
   from the graph.

## Choose the cheap variant deliberately

| | Volumetric cloud (GraphCore) | Galactic disk (GalaxyCore) |
|---|---|---|
| Motion | CPU: rewrite 2 Float32Arrays/frame | GPU: all in the vertex shader, static positions |
| Glow | `UnrealBloomPass` (full-screen pass) | second `Points` layer, `exp(-d\u00b2)` falloff — **no post-processing** |
| Randomness | `Math.random()` | seeded LCG, identical every load |
| Pick when | you have a GPU to spare | 37,000 stars, thin clients, or reproducible output |

The disk variant is the one to copy for "lots of cheap stars": hub stars via an `aSize`
attribute (~3% giants), and shared uniforms between the two layers so a cloned material
moves with its original.

## Perf levers, in order

1. Pixel-ratio cap (`Math.min(devicePixelRatio, 1.75)`, GalaxyCore uses 1.6).
2. Bloom off — it is a full-screen pass and the only expensive thing.
3. `N_NODES` down. **The O(n\u00b2) edge pass scales badly past ~4,000** — raise
   `LINKS_PER_NODE` instead.

Throttle with `visibleFrames(element)` from `obsidian-v2/shared/visible-frames.ts`
(IntersectionObserver + ResizeObserver + visibilitychange, retains the last callback) and
respect `prefers-reduced-motion`. Prefer `watchWebGLContext()` over a hand-rolled
`webglcontextlost` listener — it handles restore and exposes `dataset.webglState`.

## Non-negotiables

- Dispose every geometry, material, texture, the composer and the renderer, and
  `removeChild(renderer.domElement)`. Leaks are silent until the tab dies.
- `window` listeners (`mousemove`, `resize`) must be removed explicitly — they outlive a
  React unmount.
- `dynamic(() => import(...), { ssr: false })`: WebGL must never render server-side.
- Speak level: a real `AnalyserNode` RMS scaled `\u00d73.2` (raw RMS is far too quiet), with
  an asymmetric envelope (0.5 attack / 0.12 release) and a synthetic syllable stand-in when
  no audio plays.

Everything else — every constant, both shaders verbatim, the ranked modification table —
is in [references/graph-core.md](https://github.com/NousResearch/hermes-agent/blob/main/optional-skills/software-development/graph-core-replica/references/graph-core.md).
