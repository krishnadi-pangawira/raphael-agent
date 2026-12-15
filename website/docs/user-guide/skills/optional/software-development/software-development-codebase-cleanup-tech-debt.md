---
title: "Codebase Cleanup Tech Debt — Identify technical debt from actual code and change"
sidebar_label: "Codebase Cleanup Tech Debt"
description: "Identify technical debt from actual code and change"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Codebase Cleanup Tech Debt

Identify technical debt from actual code and change.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/codebase-cleanup-tech-debt` |
| Path | `optional-skills/software-development/codebase-cleanup-tech-debt` |
| Version | `1.0.0` |
| Author | Raphael (adapted from community via sickn33/agentic-awesome-skills) |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `technical-debt`, `code-cleanup`, `refactoring`, `impact-assessment`, `remediation` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Technical Debt Analysis and Remediation

Identify technical debt from actual code and change history, estimate its impact, and prioritize bounded improvements with explicit assumptions.

## Use this skill when

- Working on technical debt analysis and remediation tasks
- Needing guidance, best practices, or checklists for technical debt analysis and remediation

## Do not use this skill when

- The task is unrelated to technical debt analysis and remediation
- You need a different domain or tool outside this scope

## Context

The user needs a comprehensive technical debt analysis to understand what's slowing down development, increasing bugs, and creating maintenance challenges. Focus on practical, measurable improvements with clear ROI. The numbers, thresholds, staffing, and timelines below are hypothetical planning examples, not measurements, promised returns, or mandatory quality gates. Report missing cost/usage inputs as unknown; never fill them with fabricated telemetry. Review-only scope does not authorize broad refactors, policy changes, or deployment.

## Instructions

### 1. Technical Debt Inventory

Scan for all types of technical debt:

**Code Debt**
- **Duplicated Code** — exact duplicates, similar logic patterns, repeated business rules. Quantify: lines duplicated, locations.
- **Complex Code** — cyclomatic complexity >10, deeply nested conditionals (>3 levels), long methods (>50 lines), god classes (>500 lines, >20 methods). Quantify: complexity scores, hotspots.
- **Poor Structure** — circular dependencies, inappropriate intimacy, feature envy, shotgun surgery. Quantify: coupling metrics, change frequency.

**Architecture Debt**
- **Design Flaws** — missing abstractions, leaky abstractions, violated architectural boundaries, monolithic components. Quantify: component size, dependency violations.
- **Technology Debt** — outdated frameworks/libraries, deprecated API usage, legacy patterns, unsupported dependencies. Quantify: version lag, security vulnerabilities.

**Testing Debt**
- **Coverage Gaps** — untested code paths, missing edge cases, no integration tests, lack of performance tests. Quantify: coverage %, critical paths untested.
- **Test Quality** — brittle tests, slow test suites, flaky tests, no test documentation. Quantify: test runtime, failure rate.

**Documentation Debt**
- **Missing Documentation** — no API documentation, undocumented complex logic, missing architecture diagrams, no onboarding guides. Quantify: undocumented public APIs.

**Infrastructure Debt**
- **Deployment Issues** — manual deployment steps, no rollback procedures, missing monitoring, no performance baselines. Quantify: deployment time, failure rate.

### 2. Impact Assessment

Calculate the real cost of each debt item:

**Development Velocity Impact**
- Debt Item: Duplicate user validation logic
- Locations: 5 files
- Time Impact: 2 hours per bug fix (must fix in 5 places), 4 hours per feature change, ~20 hours/month
- Annual Cost: 240 hours × $150/hour = $36,000

**Quality Impact**
- Debt Item: No integration tests for payment flow
- Bug Rate: 3 production bugs/month
- Average Bug Cost: Investigation 4h + Fix 2h + Testing 2h + Deployment 1h = 9h
- Monthly Cost: 3 bugs × 9 hours × $150 = $4,050
- Annual Cost: $48,600

**Risk Assessment**
- **Critical**: Security vulnerabilities, data loss risk
- **High**: Performance degradation, frequent outages
- **Medium**: Developer frustration, slow feature delivery
- **Low**: Code style issues, minor inefficiencies

### 3. Debt Metrics Dashboard

Create measurable KPIs:

| Metric | Current | Target | Notes |
|--------|---------|--------|-------|
| cyclomatic_complexity | 15.2 | 10.0 | files above threshold |
| code_duplication | 23% | 5% | duplication hotspots |
| test_coverage (unit) | 45% | 80% | |
| test_coverage (integration) | 12% | 60% | |
| test_coverage (e2e) | 5% | 30% | |
| outdated_major deps | 12 | 0 | |
| security_vulnerabilities | 7 | 0 | |
| deprecated_apis | 15 | 0 | |

### 4. Prioritized Remediation Plan

Create an actionable roadmap based on ROI:

**Quick Wins (High Value, Low Effort)** — Week 1-2:
- Extract duplicate validation logic to shared module: 8h effort, 20h/month savings, ~150% first-month ROI
- Add error monitoring to payment service: 4h effort, 15h/month savings, ~275% first-month ROI
- Automate deployment script: 12h effort, 40h/month savings, ~233% first-month ROI

**Medium-Term Improvements** — Month 1-3:
- Refactor God class into focused services with tests and interfaces: 60h effort, 30h/month savings
- Upgrade framework version: measure compatibility and actual performance; no assumed uplift

**Long-Term Initiatives** — Quarter 2-4:
- Domain-Driven Design migration
- Architecture boundary enforcement

## Limitations

- Report missing cost/usage inputs as unknown; never fabricate telemetry.
- Review-only scope does not authorize broad refactors, policy changes, or deployment.
