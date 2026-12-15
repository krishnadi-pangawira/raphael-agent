---
title: "Apk Redteam Pipeline — Use when target has a mobile app catalogue (Play Store"
sidebar_label: "Apk Redteam Pipeline"
description: "Use when target has a mobile app catalogue (Play Store"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Apk Redteam Pipeline

Use when target has a mobile app catalogue (Play Store.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/security/apk-redteam-pipeline` |
| Path | `optional-skills/security/apk-redteam-pipeline` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `bug-bounty`, `apk-redteam-pipeline` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

## When to use this skill

Trigger when:
- Recon surfaces 1+ mobile apps under the target's developer name (Play Store dev page)
- A web app hosts `*.apk` files directly (e.g. `Recruitz.apk` found on a subdomain during one engagement)
- APK package IDs leaked via stealer logs (e.g. `com.<brand>.app`, `com.<brand>.<sub-brand>` patterns in stealer dump format)
- Customer-facing app, dealer/partner...

This skill exceeds 14000 characters and is split into reference parts. Each part is a standalone section of the original procedure.

## Parts
  - references/part-01.md
  - references/part-02.md
