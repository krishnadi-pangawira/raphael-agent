---
title: "Idx Inflation Regime Research — Use when researching Indonesian inflation effects on JCI"
sidebar_label: "Idx Inflation Regime Research"
description: "Use when researching Indonesian inflation effects on JCI"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Idx Inflation Regime Research

Use when researching Indonesian inflation effects on JCI.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/research/idx-inflation-regime-research` |
| Path | `optional-skills/research/idx-inflation-regime-research` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `indonesia`, `inflation`, `macro`, `regime`, `backtest`, `vault` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# IDX Inflation-Regime Research Skill

## When to Use

Use when researching Indonesian inflation effects on JCI stock market, building macro regime monitors, or documenting inflation-transmission research in the vault.

Use this skill when you need to research how Indonesian inflation affects the stock market, document findings in the vault, or build an inflation-based regime monitor for IDX.

## Research workflow

### Step 1 — Gather inflation history
Search for: Indonesia annual CPI inflation, Bank Indonesia inflation target band, specific crisis years (1997–98, 2008, 2013, 2022, 2026).

Key data points to capture:
- Annual inflation % by year (1959–present)
- BI inflation target band by year
- BI 7-Day Reverse Repo Rate changes
- USD/IDR exchange rate by year
- JCI annual performance

### Step 2 — Identify transmission channels
Map inflation → stock market through four channels:
1. Direct: inflation → corporate margins → stock prices (weak/significant depending on sector and horizon)
2. Interest rate: inflation → BI rate hike → discount rate ↑ → valuations ↓ (banking most sensitive)
3. Exchange rate: inflation → USD/IDR depreciation → import costs ↑ / foreign outflows → JCI ↓ (most significant variable for IHSG)
4. Sector differentiation: consumer goods (+ long-run, − short-run), mining (+ via commodity terms of trade), manufacturers (− via input costs)

### Step 3 — Historical episodes to study
| Episode | Inflation | JCI impact | Lesson |
|---|---|---|---|
| 1997–98 Asian crisis | 58.45% (1998) | −37%, index below 500 | Currency collapse + inflation = catastrophic, technicals irrelevant |
| 2008 GFC + commodity spike | 10.23% | −50.6% | Commodity inflation + global crisis = severe drawdown |
| 2013 Taper tantrum | ~8% | Pressured, current account 4.4% GDP | Inflation + external vulnerability = currency crisis = equity selloff |
| 2022 Global inflation spike | 4.21% avg, 5.5% eop | +4.09% | Credible preemptive BI response can prevent derailment |
| 2026 MSCI rout | 3.00% (in target) | −38% YTD | Low inflation does NOT protect from regime shocks |

### Step 4 — Build the regime monitor
Track these signals weekly:
1. CPI YoY vs BI target band (1.5%–3.5%): above band = caution
2. BI7DRR direction: hiking cycle = reduce equity exposure
3. USD/IDR vs 1-year range: >17,000 or +1.5σ = caution
4. Foreign net flow: sustained outflows = caution

Composite score: count of caution triggers. Score ≥4 = HIGH CAUTION (reduce exposure, tighten stops). Score 2–3 = MODERATE CAUTION.

### Step 5 — Position sizing for inflation regimes
- Normal inflation (in target): normal position sizing (1% risk per trade)
- Elevated inflation (5–8%): reduce position size by 50%
- High inflation (>8%) or currency crisis: cash or minimal exposure
- Size for 40%+ peak-to-trough drawdown (IDX proven maximum)

## Vault documentation rules

Create pages with frontmatter: title, item-type: concept, tags, created, updated, last_verified.
Link every new page from index.md under Concepts. Use wikilinks like [[Page Name]].

## Key findings

- Inflation alone is not a significant driver of IHSG (2022–2025 regression: inflation not significant, exchange rate significant negative)
- USD/IDR is the most significant macro variable for JCI
- Consumer goods: long-run positive, short-run negative to inflation
- Banking: BI rate negative significant; inflation insignificant
- Bank Indonesia inflation targeting: formally adopted 1 July 2005, current band 2.5%±1%
- BI rate in 2026: 5.75%
- 2026 inflation: 3.00% (within target band)
- 2026 JCI: −38% YTD (MSCI-driven, not inflation-driven)

## Backtesting warnings

- Static fundamentals = look-ahead bias: do not use current yfinance .info snapshots for historical periods
- Calendar-date bias: similar dates do not produce similar results
- Price momentum: weak-form inefficient on IDX
- Factor premiums: size, value, profitability significant cross-sectionally but need point-in-time fundamental data

## Files

- Main script: ~/.raphael/cache/scratch/idx_regime_dashboard.py
- Factor screen: ~/.raphael/cache/scratch/idx_factor_screen.py
- Walk-forward backtest: ~/.raphael/cache/scratch/idx_wf_fast.py

## Running the dashboard

cd ~/.raphael/cache/scratch && uv run python idx_regime_dashboard.py

Re-run weekly. Act on deterioration, not on hope.
