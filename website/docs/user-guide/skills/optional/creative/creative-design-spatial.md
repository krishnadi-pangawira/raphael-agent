---
title: "Design Spatial — Design — spatial composition"
sidebar_label: "Design Spatial"
description: "Design — spatial composition"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Design Spatial

Design — spatial composition.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/creative/design-spatial` |
| Path | `optional-skills/creative/design-spatial` |
| Version | `1.0.0` |
| Author | Raphael (adapted from connerkward/ckw-design-skill via sickn33/agentic-awesome-skills) |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `design`, `spatial`, `composition`, `ui`, `layout`, `horizontal-overflow`, `task-order` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Design — spatial composition

A model cannot trust its own UI output. Everything follows from two failures.

## 1. It can't see what it made

UI is generated as a token stream, never as pixels — so the model cannot perceive collisions, overlap, imbalance, or broken spacing.

**Render it and judge the image, not the code.** Serve with any static server (e.g. `python3 -m http.server` or `npx serve`) and screenshot headless via Playwright. Screenshot at a few widths.

**Critique with fresh eyes — not your own.** Grading your own output rationalizes it. Use a separate judge — a subagent that did *not* write the page — and tell it to hunt for what's *wrong*: collisions, edge tangents, ragged alignment, lopsided weight, no clear focal point, breaks at some width. Fix, re-render, re-judge.

## 2. Its first idea is the average

Whatever it produces first is the mean of its training data. Treat your first instinct as the mean and deviate deliberately — toward *this product's specific world* (use design-thinking's domain / color-world / signature as the direction), not toward another trend. If the result could be any startup, you shipped the mean.

**Don't prescribe a style.** Any fixed rule — a 12-col grid, an 8-point scale, "mono = data" — becomes next cycle's mean. Prescribe the **process, not the look**: see it with fresh eyes, and push off the average toward the domain.

For iterative spatial tuning, a local page with live controls (sliders, pickers, drag handles) beats one-shot critique.

## 4. NEVER ship horizontal overflow — THE mandatory gate, no exceptions

**BLOCKING GATE.** You may not call any web UI "done", "working", "fixed", or "looks good" until you have run the `scrollWidth` check below at a narrow width THIS turn and seen `0`. Not "I added overflow-x:clip so it's fine." MEASURE. Narrow. Every time. If you didn't check, say "haven't checked overflow yet" instead of claiming done.

A side-to-side scrollbar that doesn't match the content is the single most common layout failure, and it ships repeatedly because it's invisible at desktop width.

**Default defenses to apply up front:**
- Header / nav / toolbar rows: `flex-wrap: wrap`, never `nowrap`.
- Use clipping only for intentional decorative overflow after checking focus rings, menus, and offscreen content; do not apply it globally to conceal a layout defect.

**The check — run before calling ANY page done:**
`document.documentElement.scrollWidth - document.documentElement.clientWidth` must equal `0`, tested at dev width AND resized narrow (≤1024px, and phone width ~390px). If > 0, find the offender:
```js
document.querySelectorAll('*').forEach(el=>{
  const r=el.getBoundingClientRect();
  if(r.right>innerWidth+1||r.left<-1) console.log(Math.round(r.right), el);
});
```

**Safety net:** `overflow-x: clip` on `body` (prefer `clip` over `hidden` — it won't break `position:sticky`/anchored layouts). But a net is not a fix — find and kill the root cause:
- `position:absolute` + `white-space:nowrap` anchored at an edge — anchor edge labels inward instead.
- `100vw` — includes scrollbar width (~15px), guaranteeing overflow on vertically-scrolling pages. Use `100%`.
- flex/grid children without `min-width:0` — they refuse to shrink below content. Add `min-width:0`.
- long unbreakable strings (URLs, hashes, tokens): `overflow-wrap:anywhere` or `word-break:break-word`.
- fixed pixel widths wider than the viewport; large negative margins; oversized `position:absolute` elements.

## 5. Lay out in TASK order — minimize transition cost

Before placing elements, walk the user's actual step sequence for completing the page's action, then arrange elements in that same perceptual/view order. The layout should read like the task: orient → work → confirm.

- **Orient at top:** controls/options up top tell the user what the page is for before they commit to reading.
- **Confirm where the work ENDS:** if the task is "review a long list, then act" (approve, flag, submit, save), action buttons must ALSO exist at the bottom — where the user's eyes and cursor are when they finish.
