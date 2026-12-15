---
title: "Provider Preferences Extension — Use when extending the 9router-go provider steer object"
sidebar_label: "Provider Preferences Extension"
description: "Use when extending the 9router-go provider steer object"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Provider Preferences Extension

Use when extending the 9router-go provider steer object.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/provider-preferences-extension` |
| Path | `optional-skills/software-development/provider-preferences-extension` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `9router-go`, `provider-preferences`, `routing`, `chat` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Extending the request-level provider preferences

## When to Use

Use when extending the request-level `provider` steering object in
`internal/handlers/chat/provider_prefs.go` — a new field on
`providerPreferences`, a price/eligibility filter, or a change to
`allowsSingle` / `filterCandidates`.

`docs/provider-preferences.md` is the source of truth for which fields are in
v1 and which are deferred, so update it in the same change.

## Every candidate path already funnels through two functions

Do not add a gate per lane. Grep the executor's entry points and thread the
filter through what is already there:

- combo members → `resolveModelWithPrefs` → `filterCandidates`
- capacity-adapter injection → `enforcePrefs` → `filterCandidates`
  (`chat.go`, `responses.go`)
- fallback-combo recursion → `combo.go` → `filterCandidates` on the
  **flattened** members, at the recursion sites, not only the top-level combo
- single-model requests → `allowsSingle`

Run a new filter over the survivors **after** the membership rules, so the
400 a client sees names the preference that actually emptied the set.

## An optional wire axis is a pointer, never a zero-valued scalar

`max_price.prompt` absent means "no cap on this axis", which a `float64`
reads as a ceiling of zero and 400s a request that asked for nothing. Same
trap `allow_fallbacks` already documents: use `*float64` and an `armed()`
gate that is false when every field is nil. Unit-test the
field-absent-default case for every optional scalar.

## `active()` is load-bearing — an armed filter must join it

`active()` returns true only when the steer can change routing or the cache
key. A filter that removes candidates must be in that predicate, or a
steered request shares a cache key with an unsteered one. Pin it directly
with a test that renders `canonical()` for the armed, unarmed, and absent
cases and asserts the first is non-nil and names the field while the other
two are nil.

## `allowsSingle` needs the model, not just the provider

Any per-candidate check keyed on provider *and* model (price, context window,
modality) must take both. The one caller is `resolveModelWithPrefs`, which
holds `info.Model`; its test table gains a column, not a rewritten
assertion.

## Fail closed on an unpriceable candidate

A candidate the pricing table cannot price is **removed**, not waved through
— a ceiling that cannot be checked is not a ceiling (OpenRouter documents the
same behaviour). Free models price at zero via `pricing.IsFreeModel` and pass.
State the cost in the docs: a model with a table gap becomes unreachable
under an armed ceiling, and a bare entry with no `/` has no model part and is
also dropped.

## `pricing.GetPricingForModel` is not free on a miss

It scans the ~50-row pattern table linearly after the exact lookups miss.
Per candidate per request is acceptable while the field is opt-in, but note
the cost in the PR and name the memoized lookup as the upgrade path if a
combo with many unpriced members proves hot.

## Removing a field from the "Not in v1" doc list

`docs/provider-preferences.md` keeps a deliberate list of deferred fields.
Striking one out of it is part of the change; leaving it behind makes the doc
contradict the code on the next read.

## A capability filter must assert REMOVAL, not ordering — or it passes on base

`ReorderByCapabilities` (`combo.go:449`) already **ranks** a combo member
that satisfies more of a requirement first. So a test that asserts "the
tools-carrying request is served by the tool-capable member" passes on
`origin/main` and proves nothing about a new capability filter.

The observable a new filter adds is removal: the unsupporting member is not
merely ranked last, it is not reachable as a fallback. Shape the test so
that distinction is observable — make the supporting member **fail on
purpose**, then assert the unsteered request is served by the fallback while
the steered one has nowhere to go. That version fails on base with the
demoted-not-removed message, which is the sentence that makes the point.

Run every new test on a pristine base worktree before writing "every new
test fails on base" anywhere. This trap is what that check is for.

## A stale `web/dist` fails the `web` package for the wrong reason

`go test ./...` needs a real, current `web/dist`. A dist copied from another
branch's checkout — or one built before the SVG-fallback provider assets
landed — reddens `9router/proxy/web` with
`expected status 200 for "/providers/<id>.png", got 404`. `cd web && bun run
build` in the worktree fixes it. It is not a regression when the diff touches
no `web/` file and CI's `test` job (which builds the SPA for real) passes —
but say that, with the rebuild, rather than calling it a flake.

## A requirement that travels with the steer is resolved at the parse point

A filter that runs in three places the body does not reach (`resolveModelWithPrefs`,
the capacity-adapter gate, the fallback-combo recursion) cannot take the
requirement as a parameter. Resolve it in `takeProviderPreferences`, which
already holds the body and already runs once per request, and let it ride the
steer — every downstream reader gets it for free.

Gate the expensive part (the body decode) on the field being armed, so a
request that does not ask for the feature pays nothing. Verify the lanes'
own existing detection calls are untouched in the diff; they usually are.

## Integration-test harness: `AddCombo` takes the name, not the id

`env.AddCombo(t, id, name, models)` — the posted `model` string must be
`name`. Posting the `id` does not fail loudly: it resolves as a single model
and yields a misleading `provider "openai" (model "combo-1") is over the
price ceiling` 400, which reads like a pricing bug and is not one.

## A self-review comment is part of finishing the PR

Before requesting review, post a comment that names: every signature you
changed with the reason, the load-bearing predicate you changed and why, the
grep that proves every candidate path is covered, the one branch you did not
close, and any cost you did not benchmark. A reviewer who has to find those
themselves spends the round on questions instead of on the change.

## On this host

`rtk` is not on PATH despite the AGENTS.md cheat-sheet using it; call `git`
directly. `gh search issues --repo <r> "<q>"` intermittently fails with a
GraphQL EOF — redirect to a file and parse that, it works on retry.
