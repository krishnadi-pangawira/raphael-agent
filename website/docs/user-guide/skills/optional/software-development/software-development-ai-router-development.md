---
title: "Ai Router Development — Use when building an AI router in Go and Rust"
sidebar_label: "Ai Router Development"
description: "Use when building an AI router in Go and Rust"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Ai Router Development

Use when building an AI router in Go and Rust.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/ai-router-development` |
| Path | `optional-skills/software-development/ai-router-development` |
| Version | `0.5.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `software-development`, `ai-router-development` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# AI Router Development

Build a local AI routing gateway that sits between AI coding tools (Claude Code, Codex, Cursor, Cline, OpenCode) and 40+ upstream AI providers, exposing an OpenAI-compatible `/v1` endpoint. Target: Go HTTP layer for high-concurrency throughput, Rust engine for memory efficiency and speed on routing/compression hot paths.

## When to Use

Use this skill when you are building a new AI routing gateway (LLM proxy) from scratch, not when managing existing 9router/9router-go instances (see `llm-router-operations` for that). It covers the Go HTTP layer + Rust engine hybrid architecture, injectable skills system, DeepSeek DSML tool-calling translation, SQLite dual-mode state, and SSE streaming.

## Procedure

### 1. Scaffold the project structure
- Create Go module (`go mod init`) and Rust engine crate (`cargo init --lib`) side by side in the repo root.
- Go owns: `net/http` server, `/v1/*` route registration, CORS, timeout middleware, auth middleware (API key + JWT), SSE streaming, SQLite access, embedded dashboard, CLI (`start`/`stop`/`status`/`bench`/`config`).
- Rust owns: provider adapters, routing logic, compression, skills registry, DeepSeek DSML translation.
- `.gitignore`: `target/`, `dist/`, `.env`, `data.sqlite`.

### 2. Define the Go/Rust boundary (IPC contract)
- The Rust engine must not import Go types. It receives structured requests (`EngineRequest`) and returns structured responses (`EngineResponse`).
- Communication: Unix socket or localhost HTTP between Go server and Rust engine.
- This decoupling allows a later pivot to pure Rust `axum` or pure Go without rewriting the engine.

### 3. Build the Rust engine core
- `RoutingEngine::dispatch_chat(model, messages, stream, ...)` — resolves model chain, loops accounts with strike-based fallback (429/5xx = strike + continue; 4xx = return immediately), translates, dispatches to upstream.
- `parse_model(model_id)` — splits `provider/model`; rejects bare model strings.
- `resolve_model_chain(model)` — returns ordered model list from combos or single model.
- `AccountManager::available(provider)` — reads active connections; `record_strike(id)` / `clear_strikes(id)` track failures.
- Executors: `DefaultExecutor` (OpenAI-compatible), `ClaudeExecutor`, `GeminiExecutor`.
- Return `DispatchResult { provider, model, connection_id, status, body }`.

### 4. Build translators (OpenAI as intermediate format)
- Define `ChatMessage`, `ChatRequest`, `ToolCall` types.
- `OpenAiTranslator::to_openai(req)` — passthrough.
- `ClaudeTranslator::to_anthropic(req)` — extracts system message into top-level `system` field; maps roles; handles thinking blocks via direct `source:target` routes for fragile pairs.
- `GeminiTranslator::to_gemini(req)` — maps to `contents`/`parts` shape.
- `ResponsesTranslator::to_responses(req)` — maps to `input` shape.
- Prefer direct `source:target` translator routes for fragile pairs (thinking blocks, non-base64 images, tool ids) to avoid lossy double-hop through OpenAI intermediate.

### 5. Add DeepSeek DSML tool-calling mode
- Dedicated translator module: `DeepSeekTranslator::to_dsml(req)` converts internal tool-call format to DSML XML-like tags; `from_dsml(response)` parses tags back into internal tool_calls and strips tags from content.
- Toggleable via config flag `deepseek_mode`.
- Do not strip `thinking`/`reasoning_effort` from Raphael requests before sending — the router accepts both bool and object spellings of `thinking` via a custom unmarshaler.

### 6. Build headroom compression pipeline
- `HeadroomPipeline::compress_text(text)` — routes content by type (git diff, JSON array, log, search, code, config, rag, generic) to specialized compressors.
- Fail-open contract: any compression error returns the body untouched; never throw.
- 5% minimum savings threshold — only keep compression if it saves at least 5%.
- `CcrStore` — content-addressed recovery cache for originals.
- Compressors: `SmartCrusher` (JSON whitespace dedup), `DiffCompressor` (keep hunk headers +/- lines), `LogCompressor` (dedupe repeated lines), `SearchCompressor` (keep titles/URLs), `CodeCompressor` (strip comments/blanks), `RagCompressor` (truncate document blocks), `ConfigCompressor` (strip comments).
- LogCompressor exact-line dedupe compresses NOTHING on real logs: timestamps and counters differ on every line, so all lines are unique and the 5% savings gate rejects the result. Pattern-normalize first (abstract timestamps, ids, numbers), dedupe on the normalized template, report `× N repeated`. 9router-go's RTK (`internal/tokensaver`, category-aware filters) is the proven reference — port it instead of writing a bespoke compressor.
- `TokenSaverPipeline` — Caveman/Ponytail prompt injection (lite/full/ultra levels) + headroom compression on tool/user content.

### 7. Build the injectable skills system
- `SkillManifest` JSON schema: `name`, `version`, `hooks`, `ui_route`, `api_route`, `description`.
- `Skill` trait: `on_request`, `on_response`, `on_compress`, `get_manifest`.
- `SkillRegistry`: register/list/invoke skills; manifests exposed to Go dashboard.
- Go dashboard reads manifests from Rust engine, renders "Skills" tab, mounts skill UI/API routes.
- Built-in skills: `9router-chat`, `9router-web-search`, `9router-web-fetch`, `9router-image`, `9router-video`, `9router-stt`, `9router-tts`, `9router-embeddings`.

### 8. Set up SQLite dual-mode state
- **Shared mode (default):** points at `~/.9router/db/data.sqlite` — same schema v2 as 9router/9router-go so providers, combos, keys, and usage history carry over; all three can interoperate on one data dir.
- **Own mode (opt-in):** `DATA_DIR` / `DB_PATH` env var creates an independent `data.sqlite` with the same schema v2.
- Oxide Router may add its own tables (skills, deepseek_mode_config) without touching 9router/9router-go known tables.
- Schema v2 tables: `settings`, `providerConnections`, `providerNodes`, `proxyPools`, `apiKeys`, `combos`, `kv`, `usageHistory`, `usageDaily`, `requestDetails`.
- Go owns SQLite writes; Rust engine reads via Go or direct file access (read-only).
- **Engine-side write actions via the IPC `action` pipeline are the exception pattern for dashboard mutations.** Add `pub data: Option<serde_json::Value>` to `EngineRequest`, add a new arm to the `action` match in `lib.rs` that performs the SQLite write through `Connection::open`, add `Data json.RawMessage` to the Go `EngineRequest` struct, and register a Go HTTP handler that forwards via `s.engine.Chat(...)` with `Action:` set. The Svelte frontend calls the HTTP endpoint normally.
- PRAGMA table_info before querying any shared-store table you have not read before — the live schema can differ from the documented one (see Pitfalls).

### 9. Build the Go HTTP layer
- `/v1/*` OpenAI-compatible routes: `chat/completions`, `messages`, `responses`, `models`, `embeddings`, `images/generations`, `audio/transcriptions`, `audio/speech`, `videos/generations`, `search`, `web/fetch`, `compress`.
- SSE streaming: byte-by-byte passthrough via `io.Reader`; client-disconnect abort via `context.Context`. Never buffer whole LLM responses in memory.
- Auth middleware: API key + JWT validation, structured 401/403 responses.
- Health endpoints: `/health`, `/ready`, version.
- Structured logging with request IDs.
- Dashboard settings that the UI edits must actually persist: validate keys, write atomically (temp file + rename), and apply saved values as flag defaults on start with explicit CLI flags still winning. Recipe: `references/embedded-spa-shell.md`.

### 10. Embed dashboard UI
- Svelte 5 + Vite dashboard.
- `//go:embed all:dist` into Go binary.
- **Register the Tailwind Vite plugin in vite.config.ts** (`plugins: [tailwindcss(), svelte()]`). Without it, `@import "tailwindcss"` still inlines the static theme + preflight into a plausible-sized CSS file while the entire utility layer is never generated — the page renders base-CSS-only and no build error appears. After every build, grep dist CSS for `display:flex` and a known utility (`.text-2xl{`); zero matches means the plugin is not wired.
- Bun can silently drop the `@tailwindcss/oxide-linux-x64-gnu` platform package (package.json present, `.node` binary absent) — that also yields zero utilities with no error. Verify the `.node` file exists, or `require('@tailwindcss/oxide-linux-x64-gnu')` exports `Scanner`.
- **Give every tab its own path** (`/dashboard`, `/dashboard/providers`, `/dashboard/usage`, ...): a TAB_ROUTES map + pushState on navigate + popstate restore in the SPA, and a Go SPA fallback serving index.html for any non-asset path, so a deep link or Ctrl+R on a tab reloads that tab and browser back/forward moves between tabs. Full recipe: `references/embedded-spa-shell.md`.
- Set `Cache-Control: no-cache` on dashboard responses from `dashboardHandler` so a dev rebuild can never leave a poisoned stylesheet entry in the browser.
- Rebuild order after ANY frontend change: `vite build` → `go build` → restart daemon. The dist is baked into the binary at compile time.
- For the 9Router-family look, port their token system (step 12), don't invent a palette.

### 11. Build CLI and verify
- `oxide start` (port/host), `stop`, `status`, `bench`, `config`.
- Graceful shutdown on SIGTERM via context cancellation.
- `cargo build` / `cargo test` for Rust; `go build` / `go test` for Go.
- Engine binary lookup from a generic cwd: check next to the CLI exe first (`~/.local/bin/engine`), then common paths; a `$CWD`-relative fallback only works when launched from the repo root.
- Verify rendered UI with COMPUTED STYLES, never DOM existence: classes exist in the DOM whether or not the stylesheet applied. In a real browser read `getComputedStyle` (`.text-2xl` → `font-size: 24px`, a card's `backgroundColor`/`borderRadius`, `document.fonts.check('16px Inter')`). A DOM-element checklist ("nav buttons exist", "copy buttons exist") passes on a completely unstyled page. Routing: load a deep link directly, click a nav entry and assert the URL changed, then `history.back()` and assert the tab restored.

### 12. The 9Router family design language (copy, don't approximate)

When this router's dashboard should look like the 9Router family (decolua/9router, 9router-go, 9router-rust), the user's expectation is a faithful copy, not an interpretation:

- **Copy their sources verbatim and adapt only the data layer — frontend AND backend.** Scope is the whole tree, not a few components: their entire `web/src` + `public/` (logos, fonts, icons) drops in and builds clean on the first pass, while a hand-rebuilt subset of the same UI burns the session across multiple rounds. Backend Go packages from their repo copy verbatim when they import nothing internal (check imports first; also read their `go.mod` — 9router-go needs Go ≥1.27 because its packages use std `encoding/json/v2`). Then adapt only the shim: enumerate the frontend's boot-path `api.*` calls (grep App.svelte) and stub every one BEFORE first launch — unknown `/api/*` paths must return JSON 404, never the SPA shell (a 200 HTML body breaks `res.json()` everywhere and reads as a dead UI). Port response contracts from their Go handler code (e.g. `sanitizeProviderConnection`: masked secrets, field whitelist), not from the TS interfaces. Re-deriving their grammar from screenshots — "looks about right" ports — gets rejected across multiple rounds; a verbatim copy landed immediately. Port tokens AND component structure; never one without the other.
- **Brand:** terracotta `#E56A4A` (scale 50–900: `#fdf1ed`, `#fadccf`, `#f4b59c`, `#ee8d6a`, `#ea7855`, `#e56a4a`, `#cc5236`, `#a64027`, `#7a2f1d`, `#4d1e12`); `--color-primary: #e56a4a`; active nav item = `bg-primary/10 text-primary` with a filled icon.
- **Themes:** light "warm paper" (`--app-bg: #fdfaf6`, surfaces `#ffffff`/`#f4f4f5`/`#e7e7e9`, borders `#e5e7eb`/`#f1f1f3`, text `#0a0a0a`/`#6b7280`/`#9ca3af`, frosted sidebar `rgba(244,241,236,.85)`) and dark charcoal (`#1a1a1a`, `#262626`/`#303030`/`#3a3a3a`, borders `#333333`/`#2a2a2a`, text `#ededed`, sidebar `rgba(30,30,30,.85)`). Wire a `dark` class on `<html>`, persist the choice, default light.
- **Radii:** `--radius-brand: 10px` (icon tiles, small controls), `--radius-brand-lg: 14px` (cards).
- **Shadows:** `--shadow-soft: 0 1px 2px rgba(0,0,0,.04)`, `--shadow-warm: 0 2px 12px -2px rgba(229,106,74,.18)` (brand tiles), `--shadow-elevated: 0 12px 28px -4px rgba(60,50,45,.06)`, focus `0 0 0 3px rgba(229,106,74,.18)`. Dark theme overrides the alphas.
- **Fonts, self-hosted (never a CDN):** Inter (body/headline), JetBrains Mono (`--font-code`, ids and paths), Material Symbols Outlined for every icon (`.material-symbols-outlined`, `.fill-1` for active). Ship latin + latin-ext subsets.
- **Sidebar:** brand tile + name/version below; nav grouped into a flat main group plus "Advanced Features" and "System" under uppercase `text-xs font-semibold tracking-wider text-text-muted/60` labels; count badges `rounded-full bg-surface-2 text-text-subtle` (warn: `bg-warning/15 text-warning`); width `w-72` (narrower wraps labels).
- **KPI cards (SummaryKpiCards):** `grid lg:grid-cols-6`, card = `bg-surface border border-border-subtle rounded-[14px] shadow-[var(--shadow-soft)] px-4 py-3`, label = `text-sm uppercase font-semibold text-text-muted`, value = `text-2xl font-bold` colored by metric (primary/info/success/warning/red-500), sub = `text-[10px] text-text-muted`. Compact numbers: `fmtCount`/`fmtBytes` (331.5M, 126.9 MB).
- **Section containers (AnalyticsView):** flat `border border-border`, no radius, no shadow; header `font-headline text-sm font-bold`; tables `text-xs` with `py-1.5` rows, `divide-y divide-border/50`, uppercase `tracking-wide` headers, mono 11px ids, `hover:bg-surface-2`.
- **TopBar:** `h-16 bg-vibrancy backdrop-blur-xl border-b border-border-subtle px-4 lg:px-8`; two-row title stack; search button `rounded-lg border border-border bg-surface-2 px-2.5 py-1.5 text-xs` with a `Ctrl K` kbd hint.
- **Terracotta landing grid** behind the main area: two 1px line-gradients at 40px, opacity .08 light / .04 dark.
- **Usage page animations** (port these when asked for "the animation"): chart line draws in (`stroke-dashoffset` keyframes) + area rises (`scaleY`); provider topology pulses the router node, marches dashed edges (`stroke-dashoffset`), and flies request packets with SVG `animateMotion` along the edge path; all wrapped in a `prefers-reduced-motion` kill switch.
- Reference sources: `decolua/9router` `src/app/globals.css` (origin), `luqman-v1/9router-go` `web/src/index.css` + `web/src/lib/nav.ts` + `web/src/lib/ui/` + `web/src/components/analytics/SummaryKpiCards.svelte` (the ported copies).

## Pitfalls

- **Engine must not import Go types.** The Rust engine is transport-agnostic; importing Go types couples the boundary and blocks a future pure-Rust pivot.
- **The shared 9router store does not match its documented schema in practice.** `usageHistory.timestamp` is ISO-8601 TEXT (`'2026-11-06T12:01:38.956Z'`) and `status` is TEXT (`'success' | 'ok' | error text`) — not integer epoch and numeric status; integer-typed reads fail with `Invalid column type Text`. PRAGMA the table first, group days with `substr(timestamp,1,10)`, and branch success on `status IN ('success','ok')`.
- **The Go/Rust action contract is hand-maintained with no compiler check across the boundary.** Write the Go send side and the Rust receive arm in one edit and exercise the action through the real HTTP path (`curl -X PUT …`) before wiring the UI — a field mismatch (Go sends `{"id","active"}` in `data`, Rust reads `req.connection_id`) surfaces only as a runtime `missing X` error, and an id-type mismatch (UI sends a provider id, SQL matches only connection id) updates zero rows silently. Provider-level actions should match `WHERE id = ?1 OR provider = ?1`.
- **A failed engine action arrives as a successful response with status 0.** The Go handler's `err != nil` check misses it — the error text sits in `body.error`. When a dashboard endpoint returns empty, probe the engine directly: start `engine <socket>`, send one JSON line over the unix socket (the request must include `deepseek_mode` — it is a required field), and read `body.error`. That probe is what surfaces schema and dispatch bugs the HTTP layer hides.
- **When a dashboard list shows wrong or empty state, curl the raw endpoint and diff its fields against what the component reads before touching UI code.** A 200 with a plausible body can omit the field the UI needs (engine `list_connections` never emitted `isActive`), and a `WHERE isActive = 1` filter that serves routing silently hides the disabled rows the dashboard must display — split display queries from routing queries when their row sets differ.
- **Svelte 5 components compile to functions; `new App({target})` fails silently.** Svelte-4-style mounting leaves `#app` empty — no crash in the prod bundle, HTTP 200, white page. Use `import { mount } from 'svelte'; mount(App, { target: document.getElementById('app')! })`.
- **Never mix `$derived` with plain `let` in the same Svelte 5 component.** One rune anywhere puts the file in runes mode, where plain `let` is a non-reactive plain variable — a `loading` flag assigned false in a `.finally()` never re-renders (spinner forever, no error). All mutable state in runes-mode files must be `$state(...)`.
- **`$derived.by` arrays don't reliably re-render `{#each}` blocks.** In runes mode, a `$derived.by(() => [...])` computed from reactive state may compute a new array, but Svelte's `{#each}` doesn't detect the identity change — sections render empty even though the derived value is correct. Fix: compute the array imperatively into `$state` inside `load()` or `onMount`, mutate that state rather than deriving it, and read the state in the template each-block.
- **A missing child-component import compiles clean and dies silently at runtime.** The template's `<ProviderCard>` throws `ReferenceError: ProviderCard is not defined` on first render; the shell still mounts and the route renders `<!---->` — empty page, HTTP 200, no build error. Add the import in the same edit that introduces the component tag, and when a Svelte page renders empty, capture runtime JS errors (CDP `addScriptToEvaluateOnNewDocument` + `goto_url`, see the browser-harness skill) before touching data plumbing.
- **A CSS file nothing imports never reaches the Vite bundle.** Vite processes only imported entries; an orphaned `index.css` yields a dist CSS of a few hundred bytes with just scoped component styles. Check dist CSS size after `vite build` — a themed dashboard should be tens of KB.
- **The Tailwind Vite plugin must be registered (see step 10).** Missing plugin = zero utilities with a plausible CSS file and no error. Grep dist CSS for `display:flex` after every build.
- **Brave Shields can block the stylesheet on localhost.** The page then renders base-CSS-only (dark body bg from the `body{}` rule, Times New Roman, no layout) and looks "unstyled" — the same symptom as a broken build. Distinguish by loading the page in a browser without Shields (a private window with shields down, or Raphael's managed browser via browser_exec with `use_real_profile: false`).
- **Browser cache can serve a dead stylesheet across hard reloads.** During dev rebuilds, set `Cache-Control: no-cache` on all dashboard responses (Go `dashboardHandler`) so revalidation always happens; content-hashed URLs make rotation instant.
- **`//go:embed dist/*` is baked at compile time.** Frontend rebuilds change nothing until the Go binary is rebuilt and the daemon restarted; a stale binary serves stale asset hashes. Verify freshness before debugging the UI: compare the served `<script src>` hash against `dist/assets/` filenames, then grep the SERVED bundle for a distinctive string literal from the new code — minifiers rename identifiers, so grepping for a function name reports 0 matches even on a fresh bundle.
- **`fs.Stat(fsys, r.URL.Path)` fails for EVERY path — io/fs paths are unrooted.** The leading slash makes Stat error, so every static file outside `/assets/` (provider logos, favicons) falls through to the SPA shell as `text/html` with HTTP 200 — broken-image icons everywhere while `/assets/*` works, because FileServer strips the slash itself. Stat `strings.TrimPrefix(r.URL.Path, "/")`, and confirm with `curl -sI` that the content-type is `image/png` (a 200 alone proves nothing — the shell also answers 200).
- **Killing the oxide parent orphans the engine subprocess.** After stopping oxide, `pgrep -af 'engine /tmp'` and kill leftovers; a stale engine holds `/tmp/oxide-engine.sock` and confuses the next start.
- **`pkill -f "oxide start"` kills the tool's own shell.** The pattern matches the wrapping `bash -lc` command string. Use `pkill -xf "/path/to/oxide start"` (exact process name) or kill by PID from `pgrep`.
- **Never gate the next build step on a piped grep's exit code.** `cargo build 2>&1 | grep -E 'warning|Finished' && go build …` continues past compile errors — grep exits 0 because it matched warnings, not because cargo succeeded. Grep the output for `error[` explicitly, and verify the rebuilt binary's mtime before restarting: a stale engine binary keeps running while you conclude the fix didn't work.
- **Stream, don't buffer.** Buffering whole LLM SSE responses in memory defeats the low-RSS goal and breaks streaming for long completions.
- **Fail-open compression.** Any compression/translation error returns the body untouched; throwing breaks the request.
- **Strict provider isolation.** Never cross-alias providers (antigravity ≠ opencode). Routing decisions come from explicit catalog registration, not substring matching on model names.
- **SQLite shared mode writes from Go only.** Rust reading the same DB concurrently is fine for reads, but writes must go through Go to avoid lock contention and schema drift.
- **`thinking` field accepts both bool and object.** Go's default `json.Unmarshal` rejects `thinking: {"type":"enabled"}` for a `bool` field — use a custom unmarshaler type that handles both spellings.
- **Upstream LLM latency is the real bottleneck.** 32k RPS from Go is router-layer throughput; actual production throughput is limited by upstream model response times (seconds), not the router.

## References

- `references/sqlite-dual-mode.md` — shared vs own SQLite mode, schema v2, interop rules.
- `references/embedded-spa-shell.md` — per-tab routing, SPA fallback, cache headers, dashboard settings persistence.
- `references/deepseek-dsml-translation.md` — DSML tool-calling format specification and translation rules.
- `references/go-rust-ipc-contract.md` — structured request/response schema for the Go/Rust boundary.
- `references/9router-family-design-language.md` — token values and component grammar for the 9Router-family port.

## Deliverables

- `oxide-router` Go binary with CLI subcommands.
- Rust engine shared library or sidecar.
- `/v1/*` OpenAI-compatible API with SSE streaming.
- SQLite schema v2 (shared at `~/.9router/db/data.sqlite` or own path).
- Headroom compression pipeline + Caveman/Ponytail injection.
- Injectable skills tab with Rust skill registry + Go dashboard mounting.
- DeepSeek DSML tool-calling mode (toggle).
- Benchmark command measuring req/s, p50 latency, failures.
- Deep-linkable tab URLs with SPA fallback and per-tab reload.

## Not in v1 (deferred)

- OAuth browser login flows (API-key only initially).
- Cloud sync.
- Pure Rust axum pivot (engine is decoupled so it's possible later).
- WASM skill modules (skills start as Rust shared libs or dynamic registrations).
- Settings that change engine wiring at runtime (e.g. db_mode switching the live engine's store without a restart).

## Related

- `llm-router-operations` — operational workflows for running 9router/9router-go instances alongside this new router.
