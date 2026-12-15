---
title: "Db Context Propagation — Use when adding ctx to DB write functions in internal/db"
sidebar_label: "Db Context Propagation"
description: "Use when adding ctx to DB write functions in internal/db"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Db Context Propagation

Use when adding ctx to DB write functions in internal/db.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/db-context-propagation` |
| Path | `optional-skills/software-development/db-context-propagation` |
| Version | `1.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `db`, `context`, `go`, `write-path` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

## When to Use

Use this skill when you need to add `context.Context` to a database write function in `internal/db/` so the write can be cancelled or timed out — for example when a dashboard handler writes a connection row, a token refresh persists a refreshed token, or a probe writes a test result. Do not use this skill for read-only DB paths that never block a handler, or for non-DB work.

# Propagating context.Context through DB write paths

When a DB write (Exec/QueryRow/Query) is tied to an HTTP handler or background goroutine, it must accept `ctx context.Context` and use `ExecContext`/`QueryRowContext`/`QueryContext`. A context-less `r.db.Exec` holds a SQLite write lock for the full statement duration even after the handler's context is cancelled — client disconnect, timeout, or graceful shutdown cannot stop it.

## Procedure

1. **Find context-less writes.** Grep `internal/db/` for `r.db.Exec(`, `r.db.QueryRow(`, `r.db.Query(` that are not already `ExecContext`/`QueryRowContext`/`QueryContext` and have no `//nolint:noctx`. Focus on write paths (INSERT/UPDATE/DELETE) first, then reads tied to handlers.

2. **Add `ctx context.Context` as the first parameter** to the DB function signature. Update the doc comment if it mentions the old signature.

3. **Switch to context methods.** Replace `r.db.Exec(...)` with `r.db.ExecContext(ctx, ...)`, `r.db.QueryRow(...)` with `r.db.QueryRowContext(ctx, ...)`, `r.db.Query(...)` with `r.db.QueryContext(ctx, ...)`. Pass `ctx` as the first argument to the SQL call.

4. **Update all callers.** Every caller must now pass a `context.Context`. HTTP handlers pass `r.Context()`. Background writers pass their existing ctx. Test files pass `context.Background()`.

5. **Chain dependent calls.** If function A calls function B (both DB), add `ctx` to A too so B receives it. Example: `CreateProviderConnectionFull` calls `NextConnectionPriority` and `sealOnWrite` — both now need ctx.

6. **Verify.** Run `go vet ./internal/db/ ./internal/handlers/...` then `go test -count=1 ./internal/db/ ./internal/handlers/dashboard/ ./internal/proxy/oauth/`.

## Always-on rules

- **No context-less DB writes tied to handlers.** `r.db.Exec`/`QueryRow`/`Query` without a context is a defect on any path reachable from an HTTP request or background writer.
- **Context first.** `ctx context.Context` is always the first parameter, before `id`, `provider`, `name`, etc.
- **`sealOnWrite` carries ctx.** It is called from `CreateProviderConnectionFull` and `ReplaceProviderConnectionPayload` — both must receive ctx and pass it through.
- **`SetConnectionSealed` carries ctx.** Called by `sealConnectionData` — must receive ctx.
- **`NextConnectionPriority` carries ctx.** Called by `CreateProviderConnectionFull` — must receive ctx.
- **Handler writes route through the sealed Repo API, never RawDB().Exec.** `ReplaceProviderConnectionPayload` seals before the write and `CreateProviderConnectionFull` seals after insert; `RawDB().Exec("UPDATE providerConnections SET data = ?")` writes credentials plaintext even when `ROUTER_MASTER_KEY` is set, and the paired `RawDB().QueryRow("SELECT data ...")` returns ciphertext that `json.Unmarshal` silently rejects — dropping the refresh token and logging the user out on the next rotation. OAuth handlers, device flows, and any path that mutates `providerConnections.data` must read via `GetProviderConnectionByID` (hydrates sealed columns) and write via `ReplaceProviderConnectionPayload` / `CreateProviderConnectionFull`.
- **Tests pass `context.Background()`.** Test files are not HTTP handlers; use `context.Background()` (not `context.TODO()`).

## Pitfalls

- **Forgetting to update `sealOnWrite` callers.** `sealOnWrite` is called from `CreateProviderConnectionFull` and `ReplaceProviderConnectionPayload`. If you add ctx to one but not the other, the build breaks on the one you missed. Grep all callers before finishing.
- **Missing `NextConnectionPriority` context.** `CreateProviderConnectionFull` calls `NextConnectionPriority(provider)` without ctx — must be `NextConnectionPriority(ctx, provider)`.
- **Test files break on signature change.** Every `CreateProviderConnectionFull(...)` call in `*_test.go` must insert `context.Background()` as the first argument. Grep the test tree for the symbol before widening.
- **Background writers have ctx too.** `UpdateConnectionData` is called from token refresh (`internal/proxy/oauth/background.go`) and session rotation (`internal/proxy/executor/gemini_web_rotation.go`) — both already receive ctx and should pass it.
- **`GetProviderConnectionByID` hydrates; `RawDB().QueryRow` returns ciphertext.** The single-row reader calls `r.hydrate(&conn)` which opens sealed columns into `conn.Data`. `RawDB().QueryRow("SELECT data ...")` returns the raw stored value — ciphertext with vault on — so any caller that unmarshals it silently gets nothing. Always read existing connection data through `GetProviderConnectionByID`, never through `RawDB().QueryRow` on the `data` column, when writing vault-aware code.
- **`ProviderConnection.Name` is `*string`, not `string`.** `GetProviderConnectionByID` returns `*models.ProviderConnection` whose `Name` field is a pointer. Deref safely (`if existing.Name != nil { name = *existing.Name }`) before passing to `ReplaceProviderConnectionPayload`, which expects a plain `string`.
- **Goroutine writers need their own ctx.** `storeAntigravityProjectID` runs in a `go func()` with no in-scope context — use `context.Background()` there (top-level goroutine boundary), not the handler's `r.Context()` which may already be cancelled.
- **Add ctx to the function signature before switching `Exec` → `ExecContext`.** If you replace `r.db.Exec(` with `r.db.ExecContext(ctx,` across functions that don't yet have a `ctx` parameter, those functions fail to build. Add `ctx context.Context` as the first parameter to every affected function's signature first, then switch the SQL call to its Context variant.
- **Standalone wrapper functions need ctx too.** A package-level function like `ResetProviderHealth` in `health.go` that delegates to a Repo method must gain `ctx context.Context` when the Repo method does, and every caller must pass `r.Context()` or `context.Background()`.

Skills are procedural memory: patch in place instead of rewriting, one rule per lesson, imperative rule plus why, no logs, no dates, no incident narration.
