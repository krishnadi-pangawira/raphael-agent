# Embedded SPA shell: routing, caching, settings persistence

Patterns for the Go-embedded Svelte dashboard that are only needed when building or changing the shell. The user's expectations that drive this file:

- Every tab owns its own URL, so Ctrl+R resets only that tab and links are shareable.
- Settings edited in the dashboard actually persist and survive restarts.

## 1. Per-tab routing (SPA inside a Go binary)

Frontend:

- `lib/router.ts`: `TAB_ROUTES: Record<tab, path>` (e.g. `/dashboard`, `/dashboard/endpoint`, `/dashboard/providers`, `/dashboard/usage`), the inverse `ROUTE_TO_TAB`, and `pathToTab(pathname)` that strips trailing slashes and falls back to the default tab.
- Initial tab: `typeof window !== 'undefined' ? pathToTab(window.location.pathname) : 'dashboard'` — a deep link must render the right tab on first paint, not flash the root first.
- `navigate(tab)` sets the tab AND `window.history.pushState({tab}, '', TAB_ROUTES[tab])` when the path differs.
- `onMount`: `popstate` listener sets the tab from `pathToTab(location.pathname)`; return the cleanup that removes it.
- Sidebar entries are `<a href={TAB_ROUTES[id]}>` with `onclick` that `preventDefault()`s and calls navigate — so the URL bar, middle-click, and copy-link all work even though navigation is client-side.
- nav id types live in the router module; feature files re-export rather than redefining them.

Backend (`dashboardHandler` in cmd/oxide/main.go):

```go
w.Header().Set("Cache-Control", "no-cache")
if r.URL.Path != "/" && !strings.HasPrefix(r.URL.Path, "/assets/") {
    // io/fs paths are unrooted: Stat("/providers/x.png") errors on every
    // leading-slash path, bouncing all static files to the SPA shell.
    if _, err := fs.Stat(subFS, strings.TrimPrefix(r.URL.Path, "/")); err != nil {
        http.ServeFileFS(w, r, subFS, "index.html")
        return
    }
}
http.FileServer(http.FS(subFS)).ServeHTTP(w, r)
```

The stat check first so real files (favicon, manifest, `/providers/*.png` logos) still serve with their real content-type; only unknown non-asset paths fall back to the shell. Without this, a reload on `/dashboard/usage` 404s. Verify the static path serves `image/png` via `curl -sI` — HTTP 200 alone is not proof, the SPA shell also answers 200 with `text/html`.

Verify in a real browser: load a deep link and assert the tab renders; click a nav entry and assert `location.pathname` changed; `history.back()` and assert the tab restored.

## 2. Cache headers on the embedded dashboard

- One rule for everything the dashboard serves: `Cache-Control: no-cache`. The frontend rebuild wipes and rewrites dist, so any long-lived entry (especially `immutable`) can pin a broken stylesheet for the life of the profile, surviving even hard reloads.
- Long-lived caching is FORBIDDEN until the user confirms the dashboard is otherwise final. When it is justified, only `/assets/*` (content-hashed) may be pinned, and a CSS hash rotation (`touch index.css` → rebuild) is the escape hatch for an entry already poisoned.

## 3. Settings that persist (Go)

A `PUT` that logs and returns `{"success": true}` without writing anything is a lie the UI will happily display as saved. The real pattern:

- File: `~/.oxide-router/settings.json` (create the dir; `os.WriteFile` to a `.tmp` path, then `os.Rename` for atomicity).
- `GET /api/settings`: defaults from the running process (`db_mode`, `data_dir`, version, port) with file values merged over.
- `PUT /api/settings`: decode, then keep ONLY known keys that pass a validator (`db_mode` ∈ {shared,own}; `port` ∈ [1024,65535]; `data_dir` non-empty string); unknown keys drop silently. Merge into the file, write atomically, return the merged map plus `"saved": true`.
- On `oxide start`, apply the file as flag defaults — but ONLY for flags the user did not pass explicitly. Collect explicit flags with `cmd.Visit(func(f *flag.Flag){...})` after Parse, then `cmd.Set(...)` the saved values for the rest. An unconditional `cmd.Set` after Parse overrides the user's own `--port`.
- Settings whose effect needs process state (db mode changes the engine's store) apply on next start — say so in the UI copy, and reset test values back to the live mode before finishing.

## 4. Diagnosing an empty dashboard endpoint

A failed engine internal action returns a normal-shaped response with `status: 0` and the error inside `body.error` — the Go handler's `err != nil` guard does not catch it. Probe the engine directly:

```python
import socket, json
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.settimeout(8)
s.connect('/tmp/probe.sock')
req = {"model":"__internal__","messages":[{"role":"user","content":"x"}],
       "stream":False,"deepseek_mode":False,"action":"usage_stats"}
s.sendall(json.dumps(req).encode() + b'\n')
print(json.loads(s.recv(200000)).get("body"))
```

Start the engine as `engine /tmp/probe.sock` on a scratch socket (not the daemon's — a second engine on the same socket path steals it). `deepseek_mode` is REQUIRED in the request; omitting it fails with `missing field 'deepseek_mode'` before the action ever runs.
