---
title: "Bug Hunter Orchestrator — Use when starting a bug-hunting or red-team engagement"
sidebar_label: "Bug Hunter Orchestrator"
description: "Use when starting a bug-hunting or red-team engagement"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Bug Hunter Orchestrator

Use when starting a bug-hunting or red-team engagement.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/security/bug-hunter-orchestrator` |
| Path | `optional-skills/security/bug-hunter-orchestrator` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `bug-bounty`, `orchestrator`, `dispatch`, `red-team`, `wapt` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Bug Hunter Orchestrator — Raphael Integration

Entry point for the **elementalsouls/Claude-BugHunter** bundle, integrated into Raphael's skill library. 85 skills across hunt methodology, per-vuln-class hunting, platform-specific attacks, recon, reporting, and validation — all triggered by topic, not by name.

## How to use

Describe your target and goal in plain English. This orchestrator loads the matching skill automatically. Do not invoke skills by name.

**Example:**
- `"testing /api/v1/invoices/{id} as another user"` → loads `hunt-idor`
- `"XSS in the search box"` → loads `hunt-xss`
- `"SSRF via PDF generator"` → loads `hunt-ssrf`
- `"new target, don't know where to start"` → loads `bb-methodology` (Phase 0: mode confirmation)

## Skill index by category

### Methodology & Mindset (load first on any new engagement)
- `bb-methodology`
- `bug-bounty`
- `redteam-mindset`

### Recon & Asset Discovery
- `offensive-osint`
- `recon-scope-triage`
- `supply-chain-attack-recon`
- `web2-recon`

### Per-Vuln-Class Hunting (58 skills)
- `hunt-api-misconfig`
- `hunt-aspnet`
- `hunt-ato`
- `hunt-auth-bypass`
- `hunt-brute-force`
- `hunt-business-logic`
- `hunt-cache-poison`
- `hunt-captcha-bypass`
- `hunt-cicd`
- `hunt-clickjacking`
- `hunt-cloud-misconfig`
- `hunt-cors`
- `hunt-csrf`
- `hunt-deserialization`
- `hunt-dispatch`
- `hunt-dom`
- `hunt-exceptional-conditions`
- `hunt-file-upload`
- `hunt-fintech-graphql`
- `hunt-forgot-password`
- `hunt-graphql`
- `hunt-grpc`
- `hunt-host-header`
- `hunt-html-injection`
- `hunt-http-smuggling`
- `hunt-idor`
- `hunt-jwt-crypto`
- `hunt-k8s`
- `hunt-laravel`
- `hunt-ldap`
- `hunt-lfi`
- `hunt-llm-ai`
- `hunt-mfa-bypass`
- `hunt-misc`
- `hunt-nextjs`
- `hunt-nodejs`
- `hunt-nosqli`
- `hunt-ntlm-info`
- `hunt-oauth`
- `hunt-open-redirect`
- `hunt-race-condition`
- `hunt-rag-vector`
- `hunt-rce`
- `hunt-saml`
- `hunt-session`
- `hunt-shadow-api`
- `hunt-sharepoint`
- `hunt-source-leak`
- `hunt-spa-api`
- `hunt-springboot`
- `hunt-sqli`
- `hunt-ssrf`
- `hunt-ssti`
- `hunt-subdomain`
- `hunt-tls-network`
- `hunt-websocket`
- `hunt-xss`
- `hunt-xxe`

### Platform-Specific Attacks
- `apk-redteam-pipeline`
- `bb-local-toolkit`
- `cloud-iam-deep`
- `enterprise-vpn-attack`
- `exploit-completion`
- `ios-redteam-pipeline`
- `m365-entra-attack`
- `meme-coin-audit`
- `mid-engagement-ir-detection`
- `okta-attack`
- `osint-methodology`
- `regression-hunting`
- `security-arsenal`
- `vmware-vcenter-attack`
- `web3-audit`

### Reporting, Triage & Validation (load last, before submitting)
- `bugcrowd-reporting`
- `evidence-hygiene`
- `redteam-report-template`
- `report-writing`
- `triage-validation`

## 5-Phase Non-Linear Workflow

The bug hunter workflow is non-linear — move freely between phases, and return to a previous phase when stuck.

1. **Recon** — Maximize attack surface (subdomains, live hosts, tech stack, JS analysis)
2. **Map** — Understand the app like its developer (auth model, business flows, hidden params)
3. **Find** — Find the bug (error-based first, then blind, then OOB)
4. **Prove** — Escalate to maximum business impact (chain to ATO, financial loss, RCE)
5. **Report** — Validate with the 7-Question Gate, then write the submission

**Stuck?** Return to the previous phase. New endpoint found during testing? Return to Phase 2 (Map). WAF blocking at Phase 4? Use bypass techniques from `security-arsenal`.

## Discipline Gates (non-negotiable)

These kill false findings before they reach a triager:

- **Body-Diff Rule**: A bypass claim requires response body differential, not just status code.
- **Marker Discipline**: OOB/reflection markers must be unique, 8+ chars, no English words.
- **Statistical-Sample Rule**: Timing claims need n ≥ 10 interleaved trials per group, mean ≥ 2σ above control.
- **Shell-Loop Ban**: >5 iterations → use Python with try/except, not shell for-loops.
- **OOB-Or-It-Didn't-Happen**: Blind SSRF/XXE requires Collaborator confirmation.

## Command files (assets/commands/)

Slash-command equivalents from the original bundle, kept as reference:

- `commands/autopilot.md`
- `commands/chain.md`
- `commands/diff.md`
- `commands/hunt.md`
- `commands/intel.md`
- `commands/memory-gc.md`
- `commands/pickup.md`
- `commands/recon.md`
- `commands/remember.md`
- `commands/report.md`
- `commands/scope.md`
- `commands/surface.md`
- `commands/token-scan.md`
- `commands/triage.md`
- `commands/validate.md`
- `commands/web3-audit.md`

## Related skills & chains

Each hunt-* skill lists its own cross-references (e.g. `hunt-idor` chains to `hunt-ato`, `hunt-xss`, `hunt-graphql`). Follow those links to compose findings into Critical-severity chains.

---

*Source: elementalsouls/Claude-BugHunter (85 skills, 16 commands, 681 disclosed-report patterns). Integrated into Raphael's skill library at `skills/bug-hunter/`.*
