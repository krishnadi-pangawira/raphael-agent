---
title: "Vmware Vcenter Attack — Use when recon shows port 443 with vCenter banner, `/ui`"
sidebar_label: "Vmware Vcenter Attack"
description: "Use when recon shows port 443 with vCenter banner, `/ui`"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Vmware Vcenter Attack

Use when recon shows port 443 with vCenter banner, `/ui`.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/security/vmware-vcenter-attack` |
| Path | `optional-skills/security/vmware-vcenter-attack` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `bug-bounty`, `vmware-vcenter-attack` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

## When to use

Trigger when external recon shows ANY of:
- Banner: "VMware vCenter Server", "VMware vSphere Client"
- URL paths: `/ui`, `/ui/login`, `/websso/SAML2/Metadata`, `/sdk`, `/mob` (Managed Object Browser)
- TLS cert SAN includes `vcenter` / `vsphere` / `vcsa` / `psc` / `vmware`
- Workspace ONE Access / Identity Manager: `/SAAS`, `/SAAS/auth`, `/SAAS/login`, `/SAAS/horizon`
- VMware Ari...

This skill exceeds 14000 characters and is split into reference parts. Each part is a standalone section of the original procedure.

## Parts
  - references/part-01.md
  - references/part-02.md
  - references/part-03.md
