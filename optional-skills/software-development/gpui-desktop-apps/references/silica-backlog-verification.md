# Verifying a desktop-app backlog item end-to-end

The shape that works for "make this limitation stop being a limitation" work in a GPUI desktop app, in order.

## 1. Audit before implementing

A backlog line or a `not implemented yet` tag is a claim, and claims go stale. Grep for the consumer of the config key in the crate's `src/` (excluding `settings.rs`) before writing anything. Two of the settings rows already applied their keys — one of them twice, in two adjacent blocks of the same setup function — and one README limitation (`graph` depth, arrows, animate) was entirely implemented already. Deleting a stale tag and de-duplicating a doubled apply is correct work; reimplementing is waste and adds a second code path.

Same for README limitation lists: `grep -rn` the feature name across `crates/` and read the hits before believing the README.

## 2. Decide whether the missing piece is a dependency

Prefer, in order: already-present crate → stdlib → the host's own tool (`ffmpeg`, `wl-paste`, `git`) → new dependency. The video player and the clipboard HTML reader both shell out; the graph exporter used the `resvg`/`usvg` already in the tree. A new crate needs a reason the host tool cannot meet.

## 3. Prove the UI in the built app, not in `cargo test`

`cargo test --workspace` green is table stakes. Build `--release`, launch on a scratch vault with `--control /tmp/<name>.sock`, and drive it. The details that cost time are in the main SKILL.md's control-socket section: tab reuse by `open_path`, autosave lag, config read at startup, caret placement.

Fixture notes for this vault layout:

- Scratch vault under `~/.raphael/cache/scratch/<name>/`, never `/tmp` — the host prunes `/tmp` and fixtures vanish mid-session.
- Restore any `.obsidian/*.json` you overwrite; a leftover `appearance.json` silently changes the next launch.
- Screenshot with `grim -g "<x>,<y> <w>x<h>"` using the geometry from `hyprctl clients -j`, then crop the region you actually care about before handing it to vision. Vision misreads full-window screenshots at small font sizes.

## 4. Two-file honesty discipline

README and the Settings row must both change. A row that drops its `not implemented yet` tag while the README still lists the limitation leaves the app contradicting itself. When a limitation remains (a platform-specific backend, an undecoded audio track, a dropped click-to-seek), state it in the README *and* on the row's description — deliberate omission written down, never silently skipped.

## 5. Version and push

Bump `Cargo.toml` and the README badge together, in the same commit. Then verify the badge is not just written but *renders*: `curl -sS -o /dev/null -w '%{http_code}'` against the `img.shields.io` URL, and `curl -sS raw.githubusercontent.com/<owner>/<repo>/main/README.md | grep status-` to confirm the pushed copy carries it. A shields.io URL with a raw `·` returns a valid SVG; do not assume it needs encoding, check the response body title.

## 6. Commit shape

One commit per backlog item, lowercase `feat(<scope>):` subject, prose body giving the why and the deliberate omissions. When one item's work touches three features (as a "clear the last rows" pass does), say so in the subject rather than splitting into commits that each fail to build.
