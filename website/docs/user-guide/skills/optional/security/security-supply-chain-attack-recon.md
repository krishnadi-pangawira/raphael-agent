---
title: "Supply Chain Attack Recon — Use when the target has a public GitHub org, when their"
sidebar_label: "Supply Chain Attack Recon"
description: "Use when the target has a public GitHub org, when their"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Supply Chain Attack Recon

Use when the target has a public GitHub org, when their.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/security/supply-chain-attack-recon` |
| Path | `optional-skills/security/supply-chain-attack-recon` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `bug-bounty`, `supply-chain-attack-recon` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

## When to use

Trigger when:
- Target has a public GitHub organization (find via OSINT)
- JS bundles reference internal-looking package names (`@target-internal/...`, `target-utils`, `target-shared`)
- Build logs, SBOMs, or `package-lock.json` files are publicly accessible
- Target uses CI/CD that's partially public (GitHub Actions, GitLab CI, Bitrise)
- Docker images on Docker Hub/GHCR/Quay bel...

This skill exceeds 14000 characters and is split into reference parts. Each part is a standalone section of the original procedure.

## Parts
  - references/part-01.md
  - references/part-02.md
  - references/part-03.md
  - references/part-04.md
