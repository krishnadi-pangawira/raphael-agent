---
title: "M365 Entra Attack — Use when hunting m365 entra attack vulnerabilities on a"
sidebar_label: "M365 Entra Attack"
description: "Use when hunting m365 entra attack vulnerabilities on a"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# M365 Entra Attack

Use when hunting m365 entra attack vulnerabilities on a.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/security/m365-entra-attack` |
| Path | `optional-skills/security/m365-entra-attack` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `bug-bounty`, `m365-entra-attack` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

## When to use this skill

Trigger when:
- Target uses M365 / Entra ID (autodiscover.* records, login.microsoftonline.com redirects, "Microsoft Office 365" in tech-stack notes)
- You have a list of corporate emails or stealer-leaked creds
- Engagement involves "credential spray", "password spray", "Entra attack", "ATO via M365"
- You see `*.onmicrosoft.com`, `*-my.sharepoint.com`, `enterpriseregi...

This skill exceeds 14000 characters and is split into reference parts. Each part is a standalone section of the original procedure.

## Parts
  - references/part-01.md
  - references/part-02.md
