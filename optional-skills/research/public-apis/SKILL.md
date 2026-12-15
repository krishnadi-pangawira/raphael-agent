---
name: public-apis
description: Find a free API for a task; searches the public-apis list.
version: 1.0.0
author: Raphael Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  raphael:
    tags: [research, public-apis]
    category: research
---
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
