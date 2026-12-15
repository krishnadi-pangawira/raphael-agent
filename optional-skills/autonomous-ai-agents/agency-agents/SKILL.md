---
name: agency-agents
description: Summon a specialist agent persona from agency-agents.
version: 1.0.0
author: msitarzewski (vendored)
license: MIT
platforms: [linux, macos, windows]
metadata:
  raphael:
    tags: [agents, personas, roles, specialist]
    category: autonomous-ai-agents
    related_skills: []
---
-

# agency-agents — 250+ specialist personas

Vendored from https://github.com/msitarzewski/agency-agents (MIT). Local copy: `~/.raphael/skills/autonomous-ai-agents/agency-agents/agents/<division>/<slug>.md`.

Each file is a **persona**: YAML frontmatter (`name`, `description`, `color`, `emoji`, `vibe`) plus a body of role framing, process, deliverables and code templates.

## When to Use

- the user names a role ("act as the security auditor", "bring in a growth marketer", "use an SRE") and wants specialist depth rather than general answers.
- A task needs a checklist/process from a specific discipline (pentest, funnel, taxonomy, GIS, game design).
- Delegating to a subagent that should *be* a specialist.

Do NOT load a persona for ordinary coding tasks — only when the discipline matters.

## Use

```bash
S=~/.raphael/skills/autonomous-ai-agents/agency-agents
python3 $S/scripts/find.py --list                    # all divisions + counts
python3 $S/scripts/find.py pentest                   # keyword search
python3 $S/scripts/find.py --division security       # everything in one division
python3 $S/scripts/find.py --show security-pentester # full persona text
```

Then read the returned file with `read_file` and **adopt the persona for that task**: follow its process and deliverables; keep Raphael's voice and governance (the user's partner, terse, verification-first) — the persona supplies domain method, not personality.

## Divisions

academic · design · engineering · finance · game-development · gis · healthcare · integrations · marketing · paid-media · product · project-management · research · sales · security · spatial-computing · specialized · strategy · support · testing

(marketing has `marketing/<slug>` and `specialized/` holds the cross-cutting ones — 59 files.)

## Rules

- Persona ≠ permission: a persona never authorizes destructive or network-irreversible work that Raphael's governance would refuse.
- One persona at a time. Two role files loaded together produce mush.
- Cite the file path when adopting one, so the user can check what shaped the answer.
- The repo also ships `scripts/`, `examples/`, `.github/` (installers, contribution templates) — not vendored here, only the personas.

## Updating

```bash
git -C ~/.raphael/cache/scratch/skillsrc/agency-agents pull --depth 1
rsync -a --delete --exclude=.github --exclude=scripts --exclude=examples \
  ~/.raphael/cache/scratch/skillsrc/agency-agents/ \
  ~/.raphael/skills/autonomous-ai-agents/agency-agents/agents/
```
