---
title: "Jq — Expert jq usage for JSON querying, filtering"
sidebar_label: "Jq"
description: "Expert jq usage for JSON querying, filtering"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Jq

Expert jq usage for JSON querying, filtering.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/jq` |
| Path | `optional-skills/software-development/jq` |
| Version | `1.0.0` |
| Author | Raphael (adapted from kostakost2 via sickn33/agentic-awesome-skills) |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `jq`, `json`, `cli`, `shell`, `data-transformation`, `pipeline` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# jq — JSON Querying and Transformation

`jq` is the standard CLI tool for querying and reshaping JSON. Practical, expert-level usage: filtering deeply nested data, transforming structures, aggregating values, and composing `jq` into shell pipelines.

## When to Use

- Parsing JSON output from APIs, CLI tools, or log files
- Transforming JSON structure (rename keys, flatten arrays, group records)
- Using `jq` inside a bash script or one-liner
- Explaining what a complex `jq` expression does

## Basic Selection

```bash
echo '{"name":"alice","age":30}' | jq '.name'
echo '{"user":{"email":"a@b.com"}}' | jq '.user.email'
echo '[10, 20, 30]' | jq '.[1]'
echo '[{"id":1},{"id":2}]' | jq '.[]'
```

## Filtering with select

```bash
jq '[.[] | select(.role == "admin")]'
jq '[.[] | select(.comments > 5)]'
jq '[.[] | select(.active == true and .score >= 80)]'
```

## Mapping and Transformation

```bash
jq 'map(.name)'
jq '[.[] | {user: .name, years: .age}]'
jq '[.[] | . + {senior: (.age > 28)}]'
jq '[.[] | {username: .name, email_address: .email}]'
```

## Aggregation

```bash
echo '[1, 2, 3, 4, 5]' | jq 'add'
jq '[.[].price] | add'
jq 'length'
jq 'max_by(.score)'
jq 'min_by(.created_at)'
jq 'group_by(.department) | map({status: .[0].status, count: length})'
```

## String Output and Formatting

```bash
jq -r '.[] | "\(.name) is \(.age) years old"'
jq -r '.[] | [.name, .age] | @csv'
jq -r '.[] | [.name, .score] | @tsv'
jq -r '.query | @uri'
jq -r '.data | @base64'
```

## Keys and Paths

```bash
jq 'keys'
jq 'has("email")'
jq 'del(.password)'
jq '[.[] | del(.internal_id, .raw_payload)]'
jq '.. | .id? // empty'
jq '[paths(scalars)]'
```

## Conditionals and Error Handling

```bash
jq 'if .score >= 90 then "A" elif .score >= 80 then "B" else "C" end'
jq '.nickname // .name'
jq '[.[] | try .nested.value catch null]'
jq '.[] | .optional_field // empty'
```

## Shell Integration

```bash
jq '.users' data.json
jq -c '.[]' records.json | while IFS= read -r record; do echo "$record"; done
STATUS="active"
jq --arg s "$STATUS" '[.[] | select(.status == $s)]'
jq --argjson threshold 42 '[.[] | select(.value > $threshold)]'
jq -s '.' records.ndjson
gh pr list --json number,title | jq -r '.[] | "\(.number)\t\(.title)"'
```

## Best Practices

- Always use `-r` (raw output) when passing results to shell variables
- Use `--arg` / `--argjson` to inject shell variables safely — never interpolate shell variables into filter strings
- Prefer `map(f)` over `[.[] | f]`
- Use `-c` (compact) for newline-delimited JSON pipelines
- Test filters interactively with `jq -n` before embedding in scripts
- Never use `jq ... input.json > input.json` — write to a separate file first
