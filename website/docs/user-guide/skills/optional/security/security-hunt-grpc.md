---
title: "Hunt Grpc — Use when target exposes port 50051 / 443 / 8443 / 9090"
sidebar_label: "Hunt Grpc"
description: "Use when target exposes port 50051 / 443 / 8443 / 9090"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Hunt Grpc

Use when target exposes port 50051 / 443 / 8443 / 9090.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/security/hunt-grpc` |
| Path | `optional-skills/security/hunt-grpc` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `bug-bounty`, `hunt-grpc` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# HUNT-GRPC — gRPC Security

## Crown Jewel Targets

gRPC reflection enabled = full service catalog enumeration without source code. The highest-value gRPC bugs come from the architectural assumption that a service is "internal" — auth is enforced at the edge proxy, and the backend trusts any caller that reaches it. Once you reach the backend directly (exposed port, SSRF, proxy bypass), that trus...

This skill exceeds 14000 characters and is split into reference parts. Each part is a standalone section of the original procedure.

## Parts
  - references/part-01.md
  - references/part-02.md
