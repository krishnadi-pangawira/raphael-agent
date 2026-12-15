---
title: "Hunt Ntlm Info — Use when target advertises `WWW-Authenticate: NTLM` or"
sidebar_label: "Hunt Ntlm Info"
description: "Use when target advertises `WWW-Authenticate: NTLM` or"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Hunt Ntlm Info

Use when target advertises `WWW-Authenticate: NTLM` or.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/security/hunt-ntlm-info` |
| Path | `optional-skills/security/hunt-ntlm-info` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `bug-bounty`, `hunt-ntlm-info` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

## Crown Jewel Targets

NTLM info disclosure is a **Medium-severity finding when chained to context** — the leak itself is intentional protocol behavior (RFC-compliant NTLMSSP challenge), but on internet-exposed enterprise infrastructure it provides exact reconnaissance for the next stage of an attack. Highest-value targets:

- **Internet-reachable IIS / SharePoint / Exchange / OWA** with dual-au...

This skill exceeds 14000 characters and is split into reference parts. Each part is a standalone section of the original procedure.

## Parts
  - references/part-01.md
  - references/part-02.md
