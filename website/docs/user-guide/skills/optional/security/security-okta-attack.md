---
title: "Okta Attack — Use when recon shows `<tenant>"
sidebar_label: "Okta Attack"
description: "Use when recon shows `<tenant>"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Okta Attack

Use when recon shows `<tenant>.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/security/okta-attack` |
| Path | `optional-skills/security/okta-attack` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `bug-bounty`, `okta-attack` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

## When to use this skill

Trigger when:
- DNS shows `<tenant>.okta.com` or `<tenant>.okta-emea.com` (EMEA region)
- Login flow redirects to `<tenant>.okta.com/login` or `/app/<app_id>/sso/saml`
- Web pages reference `/signin/customize`, `oktapreview.com`, or `auth-js-sdk`
- Recon notes "uses Okta for SSO"
- A target has `*.okta.com` SAN in TLS cert
- Identity-fabric mapping returns Okta as IdP f...

This skill exceeds 14000 characters and is split into reference parts. Each part is a standalone section of the original procedure.

## Parts
  - references/part-01.md
  - references/part-02.md
