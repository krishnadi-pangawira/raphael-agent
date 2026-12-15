---
title: "Public Apis — Find a free API for a task; searches the public-apis list"
sidebar_label: "Public Apis"
description: "Find a free API for a task; searches the public-apis list"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Public Apis

Find a free API for a task; searches the public-apis list.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/research/public-apis` |
| Path | `optional-skills/research/public-apis` |
| Version | `1.0.0` |
| Author | Raphael Agent |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `research`, `public-apis` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# public-apis — find a free API

Catalogue: https://github.com/public-apis/public-apis (README holds every entry: `API | Description | Auth | HTTPS | CORS`).

## Use

```bash
python3 ~/.raphael/skills/research/public-apis/scripts/search.py "weather"
python3 ~/.raphael/skills/research/public-apis/scripts/search.py "crypto" --free
python3 ~/.raphael/skills/research/public-apis/scripts/search.py --list-categories
```

Output: `Name | Description | Auth | HTTPS | CORS` per hit, capped at 25. `--free` keeps only `Auth=no`.

## How it works

`scripts/search.py` downloads the README once and caches it at `~/.raphael/cache/scratch/public-apis-README.md` (24 h TTL). Stdlib only, no key.

Entries live in markdown tables; category = nearest preceding `### Heading`. `Auth` is `no`, `apiKey`, `OAuth` or `Username`.

## Rules

- The catalogue lists *availability*, not quality — say so when recommending.
- Always state the Auth column; an `apiKey` API needs a key before use.
- Never invent keys or endpoints — point at the API's own site.

Ponytail: catalogue-only, no live API calls. Add a live-probe script when a specific API is chosen.
