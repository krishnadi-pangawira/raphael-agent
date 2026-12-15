---
title: "Cloud Iam Deep — Use when an AWS key / Azure secret / GCP service account"
sidebar_label: "Cloud Iam Deep"
description: "Use when an AWS key / Azure secret / GCP service account"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Cloud Iam Deep

Use when an AWS key / Azure secret / GCP service account.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/security/cloud-iam-deep` |
| Path | `optional-skills/security/cloud-iam-deep` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `bug-bounty`, `cloud-iam-deep` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

## When to use

Trigger when:
- A cloud credential surfaces (key, secret, token, JSON file)
- SSRF chain reaches IMDS / metadata endpoint
- APK / git-leak reveals embedded cloud key
- Recon shows public S3/GCS/Azure-blob with permissions you can verify
- A Kubernetes API or service-account token is exposed
- Post-RCE on a cloud-hosted instance — pivot to cloud control plane

Do NOT use for:
- On-...

This skill exceeds 14000 characters and is split into reference parts. Each part is a standalone section of the original procedure.

## Parts
  - references/part-01.md
  - references/part-02.md
