---
title: "Hunt Csrf — Use when hunting modern CSRF — heavy emphasis on"
sidebar_label: "Hunt Csrf"
description: "Use when hunting modern CSRF — heavy emphasis on"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Hunt Csrf

Use when hunting modern CSRF — heavy emphasis on.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/security/hunt-csrf` |
| Path | `optional-skills/security/hunt-csrf` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `bug-bounty`, `hunt-csrf` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

## Shortcut: a raw HTTP client beats a real cross-origin page for header-check CSRF

A raw HTTP client (curl, Burp Repeater, any scripting client) is not a browser: it will send
whatever `Origin`/`Referer` header VALUE you set, from any path, on the same connection as your
authenticated cookie. Many apps that claim to defend against CSRF only do a naive **string check**
on the incoming `Origin`/`...

This skill exceeds 14000 characters and is split into reference parts. Each part is a standalone section of the original procedure.

## Parts
  - references/part-01.md
  - references/part-02.md
