---
title: "Cashew Expenses — Read Cashew expense data from the phone via adb"
sidebar_label: "Cashew Expenses"
description: "Read Cashew expense data from the phone via adb"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Cashew Expenses

Read Cashew expense data from the phone via adb.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/productivity/cashew-expenses` |
| Path | `optional-skills/productivity/cashew-expenses` |
| Version | `1.0.0` |
| Author | Raphael Agent |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `productivity`, `cashew-expenses` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Cashew expenses (phone -> adb -> SQLite)

Cashew (package `com.budget.tracker_app`) writes real SQLite backups to a public folder, so no root and no Termux are needed.

## Where the data is
- `adb shell 'ls -t /sdcard/Download/cashew-*.sql | head -1'` — newest automatic backup, written on app resume.
- The `.sql` file is a **SQLite 3 database** (`file` confirms), not a SQL dump. Open with `sqlite3`, never parse as text.
- App-private storage (`/data/data/...`) is unreadable without root; `/sdcard/Android/data/com.budget.tracker_app/files` stays empty. Do not chase them.

## Pipeline
`~/.raphael/bin/cashew` (python, stdlib only): `sync` pulls newest backup to `~/.raphael/state/cashew/latest.sql`; `month [days]`, `recent [n]`, `top [n]`, `q "SQL"` query it read-only. Cron `cashew-sync` (`~/.raphael/scripts/cashew-sync.sh`, no_agent, daily 03:10, deliver local) keeps the local copy fresh.

## Schema that matters
- `transactions`: `date_created`/`original_date_due` are unix seconds (use `unixepoch','localtime`), `amount` REAL (expenses negative), `income` 0/1, `name`, `category_fk`, `sub_category_fk`, `wallet_fk`, `transaction_pk` PK.
- `categories` (`category_pk`, `name`, `main_category_pk`), `wallets` (`wallet_pk`, `currency`, `decimals`), `budgets`, `objectives`, `tags`.
- Join categories on `category_fk`; join `sub_category_fk` for the parent's child.

## Pitfalls
- A `Balance Correction` category carries large balancing amounts (e.g. -2500) that are **not spending** — exclude it or totals lie.
- `adb` is USB-only here; the nightly sync delivers nothing when the phone is unplugged. Enable wireless debugging if untethered sync is needed.
- Never `pm clear`, uninstall, or touch app data: the phone is the user's main device. Pulls and screencaps only.
- Backup currency is per-wallet (`cny` here); don't assume a single unit when multiple wallets exist.
