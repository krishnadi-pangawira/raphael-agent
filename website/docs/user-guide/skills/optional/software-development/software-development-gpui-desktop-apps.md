---
title: "Gpui Desktop Apps — Use when building or modifying GPUI desktop apps in Rust"
sidebar_label: "Gpui Desktop Apps"
description: "Use when building or modifying GPUI desktop apps in Rust"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Gpui Desktop Apps

Use when building or modifying GPUI desktop apps in Rust.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/gpui-desktop-apps` |
| Path | `optional-skills/software-development/gpui-desktop-apps` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `gpui`, `rust`, `desktop`, `ui`, `rendering`, `events`, `clipboard` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# GPUI Desktop Applications

## When to Use

Use when building, modifying, or debugging Rust applications powered by GPUI (such as Zed, Silica, or custom desktop tools).

## Core Architecture & Patterns

### 1. Clipboard & Drag-and-Drop Handling

GPUI treats clipboard data as a structured item with multiple potential format entries:

- **Reading the clipboard:** `cx.read_from_clipboard()` yields `Option<gpui::ClipboardItem>`.
- **Text:** `item.text()` inspects text entries. It concatenates the *string* entries only, and an `ExternalPaths` entry falls through as its path text, so `text()` is never `None` for a file copy.
- **No HTML, CSS, RTF or custom MIME ever arrives.** gpui's Linux/Wayland backend requests a fixed list — `text/plain;charset=utf-8`, `UTF8_STRING`, `text/plain` — and its macOS backend bridges only plain text too. A rich paste is indistinguishable from a plain one through `item.text()`; there is no `ClipboardEntry::Html` and no format-selection API. When an app needs the markup flavour (auto-convert pasted HTML, keep table structure, preserve links), shell out for it: `wl-paste --type text/html` on Wayland, `xclip -selection clipboard -t text/html -o` as the X11 fallback, both guarded so a missing binary or an absent flavour returns `None` and the caller falls back to `item.text()`. Same borrow-the-host's-tool move as the `ffmpeg` video path. Verify the shelled read with `wl-copy --type text/html` and `wl-paste --list-types` before wiring it — the type has to be on the offer, not merely requested.
- **Images:** Look for `gpui::ClipboardEntry::Image(ref img)` in `item.entries`. `img.bytes` contains raw encoded or uncompressed bytes, and `img.format` denotes the `ImageFormat` (`Jpeg`, `Png`, `Webp`, etc.).
- **External files:** Look for `gpui::ClipboardEntry::ExternalPaths(ref paths)` in `item.entries`. `paths.0` is a `SmallVec<[PathBuf; 2]>`.
- **External file drop handlers:** Attach `.on_drop(cx.listener(|this, paths: &gpui::ExternalPaths, window, cx| ...))` to the top-level container `div()`. Never attach drops exclusively to nested text inputs if the entire pane should accept drops.
- **Internal drag-and-drop:** Use `.on_drag(payload, |dragged, window, cx| ...)` to construct the drag ghost preview element, and `.drag_over(|style, _, cx| ...)` on candidate drop targets to style drop indicators. The drop destination attaches `.on_drop(cx.listener(|this, payload: &T, window, cx| ...))` matching the dragged payload type.

### 2. Texture & Rendering Pipeline

- **Progress/meter fills need no hitbox:** to fill a share of a track, nest a child in a `relative()` track with `.w(gpui::relative(share))`. Reach for `canvas(...)` only when the click needs the widget's own geometry — it is a lot of machinery for a bar that only has to paint.
- **`gpui::ClickEvent` carries `position()` and nothing else.** There is no `bounds()` — a view needing its own geometry registers it from `canvas(move |bounds, window, cx| ...)` (the prepaint closure) and reads that later. Check the event struct's methods before designing around a bound you assume it exposes.
- **`on_click` / `on_mouse_down` / `on_mouse_up` live on `Stateful<Div>`, not `Div`.** `div().flex().on_click(...)` is a compile error (`no method named on_click found for struct gpui::Div`). Call `.id(SharedString::from(...))` first — that is what produces the `Stateful<Div>` the handlers are implemented on. Every clickable row needs a stable id anyway for GPUI's element identity. `on_mouse_up` also takes the button as its first argument: `.on_mouse_up(MouseButton::Left, listener)`.
- **Build a second element instead of cloning one.** `gpui::Div` is not `Clone`, so reusing the same styled div twice (`ring.clone()` for a square and a bar) fails with `method not found in gpui::Div`. Extract the construction into a closure or a small helper fn and call it twice — cheaper to read than threading `Option<Div>` around.
- **`gpui::linear_gradient` takes exactly three arguments.** Signature is `linear_gradient(angle: f32, from: impl Into<LinearColorStop>, to: impl Into<LinearColorStop>)` — there is no multi-stop variant. A hue bar or any three-plus-stop ramp has to be a stacked element or a `canvas` paint, not an argument list. Passing extra stops fails with "this function takes 3 arguments but N were supplied".
- **Image element:** `gpui::img(source)` accepts an asset path, an `Arc<gpui::RenderImage>`, or a URI (`ImageSource::Uri(url)`).
- **Remote images & HTTP client:** GPUI's native `img(url)` delegates network resolution to `cx.http_client()`. Wire an implementation of `http_client::HttpClient` on `cx.set_http_client(Arc::new(client))`. The trait only requires `send`, `user_agent`, and `proxy`. A minimal zero-Tokio implementation can check a local disk cache (`~/.cache/<app>/remote_images/<hash>`) and background-fetch misses via `curl` in a thread, returning `AsyncBody::from_bytes(data.into())`. **Do not pass `-L`.** A note is untrusted input, so `curl -L` will follow a redirect into loopback or a private network that the original URL was refused. Fetch one hop at a time instead: `-D <headers>` to dump the status line and headers, parse the code plus `Location`, re-run the destination check and DNS pin on every hop, and cap the chain. Redirect chains are the standard way past a first-hop-only allowlist.
- **Image fallbacks and loading states:** Use `img(source).with_fallback(move || div()...into_any_element())` and `.with_loading(move || div()...into_any_element())`. Note the method names: GPUI uses `with_fallback` and `with_loading`, not bare `fallback` or `loading`.
- **Interactive text & tooltips:** `InteractiveText::tooltip` takes a builder closure `Fn(usize, &mut Window, &mut App) -> Option<AnyView>`. The `usize` parameter is the character offset under the mouse cursor. Map this index against the slice's active link/tag ranges to return popovers (`AnyView`) dynamically on hover.
- **Modifier-triggered hovers & popovers:** Check `window.modifiers()` or `cx.modifiers()` using `modifiers.control` and `modifiers.platform` (note: GPUI `Modifiers` has no `command` field; use `platform` for macOS Cmd / Win key). For custom text editors, render hover popovers via `deferred(anchored().position(point).child(...))` in the overlay pass, and always invalidate/clear hover preview state on text edits (`set_text`) and viewport scrolling (`scroll_by`) to avoid floating ghost popovers.
- **RenderImage byte inspection:** GPUI `RenderImage` does not expose `.bytes()`. Access frame data via `.as_bytes(frame_index)` (e.g. `image.as_bytes(0).map_or(false, |b| !b.is_empty())`).
- **BGRA requirement:** GPUI expects pixel textures in BGRA8 format with straight alpha. When rasterizing RGBA buffers (from `resvg`, `image::RgbaImage`, or canvas bitmaps), swap channels 0 and 2 on each 4-byte chunk (`pixel.swap(0, 2)`) before wrapping into `image::RgbaImage::from_raw(...)` and `gpui::RenderImage::new(vec![Frame::new(buffer)])`.
- **Diagrams & Vector Rendering:** Avoid spawning headless Chrome or Node processes for diagram generation (e.g. Mermaid, LaTeX). Use pure Rust AST parsers and layout engines (such as `mermaid-rs-renderer` with `default-features = false` to avoid bloat and platform link issues) rendering to SVG/pixmaps with `resvg`/`tiny-skia` to keep cold start under 10ms and memory minimal.

### 2b. Painting an overlay over a shaped placeholder

When display text substitutes a construct with a placeholder and the editor paints the real thing over it (task checkboxes, math, badges), shape the placeholder as characters the text font definitely has — two figure spaces (`\u{2007}\u{2007}`) is about an em — never as a private-use or box-drawing glyph. A glyph the font lacks comes from the fallback font, and on Windows that fallback is a colour emoji for box characters. Record the placeholder's byte range in the display model (`struct TaskBox { display: Range<usize>, checked: bool }`), then after the shaped-line paint loop, for each placeholder: `line.position_for_index(start, row_height)` for the box origin, same for the end to get the room (`.filter(|end| end.y == start.y)` — a placeholder that wrapped has no room, fall back to one em), and `window.paint_quad(fill(bounds, color).border_color(border).border_widths(px(1.)).corner_radii(px(3.)))`. A tick is `PathBuilder::stroke(width)` with three `line_to`s at fractional box coordinates.

Borrow rule: the palette (or any small style struct) must be **cloned** before the paint loop. A `&palette` borrowed from `self.editor.read(cx)` held across `line.paint(..., cx)` / `paint_path(...)` calls fails E0502 — every one of those takes `&mut App`, and the immutable read borrow of `cx` is still live. Clone the struct once, drop the read, pass `&clone` inside the loop.

Text-layer limits to know before designing a style feature:

- `HighlightStyle` carries colour, weight, style, background, underline, strikethrough, fade-out — **no font size and no vertical offset per run**. Superscript/subscript rendering inside a styled run is impossible without changing gpui; do not plan a `<sup>` feature on it.
- There is no `VerticalAlign` type and `Img` has no `vertical_align` method in the pinned gpui. Do not import either; the compiler will suggest the similarly-named `text_align` as a wrong fix.
- If a display constant changes length (glyph → placeholder), display↔source offset mapping shifts with it: update the mapping tests, and make a placeholder's interior map to the construct's source end, which is what a click on it needs.

### 3. Entity State & Event Propagation

- **Seams between views:** When a child view (such as an editor, search pane, or canvas) causes storage or file-system mutations, emit an event through the context: `cx.emit(ChildEvent::FilesChanged(changes))`.
- **Subscriptions:** Parent containers subscribe via `cx.subscribe(&entity, |this, emitter, event, cx| ...)` to absorb changes into file caches, search indices, and title bars atomically.
- **Drain background work from the view that always paints, never from a modal.** A watcher thread reporting over an `mpsc` channel needs a consumer that runs every frame. The always-present root view (`Workspace::render`) is that consumer; a Settings modal or any overlay only renders while open, so draining there makes the feature silently work only inside that dialog. Publish the receiver as a `OnceLock<Mutex<Receiver<()>>>` static set once at startup, and `try_recv()` non-blockingly at the top of the root view's `render`.

### 4. Search, Replace & Text Mutations

- **Offset preservation:** When applying multiple replacements across a file buffer, sort match ranges ascending by `(start, end)` and build the output sequentially using a single output buffer (`out.push_str(&text[last..r.start]); out.push_str(&rep); last = r.end;`). Never mutate in place or sort descending without careful index shifting.
- **UTF-8 char boundaries:** Always guard slicing with `text.is_char_boundary(r.start)` and `text.is_char_boundary(r.end)` before performing range replacements to prevent runtime panics on multi-byte characters.

### 5. Workspace Test & Build Discipline

- Always pass `--manifest-path <workspace>/Cargo.toml` when executing `cargo check` or `cargo test -p <member>` from arbitrary working directories.
- Run targeted member tests (`cargo test -p <crate>`) during feature iterations, and verify full workspace integrity (`cargo test --workspace`) before tagging or pushing.
- A bin-only crate (`[[bin]] path = "src/main.rs"`, no `lib.rs`) has no lib target: `cargo test -p <crate> --lib` fails with `no library targets found in package`. Run `cargo test -p <crate> <filter>` instead — the unit tests inside `src/` still run.
- `cargo fmt --all` on a workspace that was never formatted rewrites unrelated files and buries the real diff. Format only what changed: `rustfmt --edition 2021 <file>...`, then `git checkout --` any file you did not mean to touch.
- Do not splice large Rust edits with unanchored Python string surgery. `s.index(a)` / `s.index(b)` on a nearby-but-wrong marker silently deletes the `impl` header or orphanes a function body, and the resulting cascading errors look like logic bugs. Anchor each replacement with `assert old in s` and replace one named span at a time. If a file does get mangled, restore it (`git show HEAD:<path> > /tmp/x.rs`, copy back) and reapply as numbered assert-guarded replacements — do not try to repair the broken text.
- **A test that skips itself is not passing.** An env-var gate (`if env::var("APP_E2E").is_err() { return; }`) makes a broken GUI suite report green forever. Gate on capability instead of a flag: run when `WAYLAND_DISPLAY` or `DISPLAY` is set and skip only when there is none, with `<APP>_E2E=0` as the explicit off switch. Before trusting a green e2e run, confirm it actually entered the body — one `eprintln!` per skip and `--nocapture`.
- **Three ways an e2e suite passes while testing nothing, all found at once:** the gate above; passing a temporary vault's path by value (`App::launch(&Vault::new().root)`) which drops the `TempDir` immediately and deletes the folder under the running app — bind `let vault = Vault::new();` and pass `&vault.root`; and naming a command id that does not exist (`app:save` when the registry calls it `editor:save-file`), which silently no-ops so the assertion compares stale bytes. Grep the command registry for the exact id instead of inventing one.
- **Give a spawned app a stderr file, not `Stdio::null()`.** A launch that panics leaves no trace otherwise, and every symptom reads as "the feature is missing" rather than "the process died". Redirect to a log inside the temp vault and read it when the socket never comes up.

### 6. Verify UI changes over the control socket, not by compiling

Register window input listeners in `paint`, never in `prepaint`. `Window::on_key_event` / `on_mouse_event` open with `self.invalidator.debug_assert_paint()`, so a debug build panics with `this method can only be called during paint` on the first frame that renders the element — the app exits before drawing and the surface simply never appears. `prepaint` is for measurement (font metrics, layout, bounds); `paint` is where listeners, hitboxes and input handlers belong.

A `cargo check` proves the wiring compiles; it never proves the user sees what they should. When the app binds a control socket, drive it:

1. `cargo build -p <app>`.
2. Launch on a scratch vault, arranging the surface at startup with the app's own flags: `./target/debug/<app> <scratch-vault> --settings <tab-id> --control /tmp/<name>.sock`. A startup flag that opens the modal directly is the cheap way to reach it — clicking tabs over the socket costs coordinates and flakiness. `--settings` takes the tab's Obsidian id (`community-plugins`, `core-plugins`, `appearance`), not its display label.
3. Wait for the socket file to appear, then speak newline-delimited JSON: `{"id":1,"method":"wait_loaded","params":{"timeout_ms":20000}}`, then `{"id":1,"method":"state","params":{}}`.
4. Assert against the real strings in `state.modal.rows[]` — each row carries `name`, `desc`, `control`, `value` and `tag`.
5. `{"id":1,"method":"quit","params":{}}` and remove the socket file.

Why: the strings a user reads are assembled in code paths no unit test reaches, and this is the only check that catches state wired into a view but never into the state object that feeds it. `strings -a target/debug/<app> | grep '<label>'` confirms a new string compiled in; the socket dump confirms it is on screen and correct.

Pitfall: the state dump carries every key always, using `null` for absence, so index into it without guarding each step.

Pitfalls that make a working feature look broken:

- **`open_path` typically reuses the active tab,** so `state.file.path` and `state.tabs.items` can still name the previous note right after the call. Poll `state.file.path` until it equals the path you asked for before injecting keys; otherwise you type into the old note and conclude the feature is dead.
- **The file on disk lags the editor.** Autosave is debounced, so reading the file immediately after typing shows the pre-typing content. Trust `state.status_bar_items` (the `Ln N, Col N` entry) as proof the text landed in the buffer, and send the save command before reading the file.
- **`open_path` on an empty note does not place a caret.** Click into the text area and confirm the status bar shows `Ln 1, Col 1` first; a paste with no caret writes nothing at all.
- **Hand-edited config is read at startup, not watched.** Rewriting `.obsidian/app.json` (or any per-vault JSON the app caches) mid-session changes nothing until restart. Restart before asserting a setting gates behaviour, or the gate looks broken in the safe direction and looks absent in the unsafe one.
- **A `wl-copy --type text/html` fixture is not a browser.** `wl-paste` then serves the *markup* as its plain-text fallback, because there is no separate plain entry. A real browser offers genuine plain text alongside the markup. So "with conversion off I still got HTML" is a fixture artifact, not an app bug — verify the off-path against a real source or accept the fallback as correct.

### 6a. Expose the feature's own state on the socket before hunting coordinates

When a feature's evidence is a picture (a player advancing, an animation, a highlight), add its runtime state to the `state` payload first — a small `*_state_json()` on the view, wired into the workspace dump:

```rust
pub fn video_state_json(&self) -> Value {
    match self.video.borrow().as_ref() {
        None => Value::Null,
        Some(v) => json!({ "playing": v.playing, "at": v.at, "duration": v.info.duration }),
    }
}
```

Then the check is `state.video.at` climbing between two calls, not a pixel guess. This is the diff between "I clicked somewhere and nothing seemed to happen" and "playback is at 0.44 and advancing". A screenshot confirms what state already proved; it cannot prove motion on its own.

**Proof of motion:** crop the element's box in two screenshots ~0.5s apart and diff them — `ImageChops.difference(a.crop(box), b.crop(box)).getbbox()` non-`None` plus a changed-pixel count means the surface is live. A single still cannot distinguish "playing" from "paused on frame 1".

**Finding the element's box:** threshold the screenshot for saturated pixels and take the bbox rather than eyeballing coordinates off a vision description. Vision returns approximate boxes that miss by enough to land on the wrong widget.

**Activate the window before injecting clicks.** `window{activate:true}` first, and assert `state.window.active` came back `true`. A control-socket click on an inactive window is delivered (or dropped) without the app's handlers firing, which reads exactly like a broken feature.

Pitfall: `pkill -f '<pattern>'` and `pgrep -af '<pattern>'` match the shell running them, so the command kills its own parent (exit `-15`) or reports the process as still alive right after it exited. Bracket one character in the pattern — `pkill -f '[t]arget/release/<app> /tmp/vault'`, `pgrep -af '[f]fmpeg'` — and re-run `pgrep` alone before concluding a child process leaked.

### 7. Right-click context menus on tree/list rows

Use this pattern when adding right-click context menus to tree or list rows in GPUI views (e.g. Silica outline, search, tags, properties panes):

1. **Add a target variant.** Extend the side-pane target enum with a variant carrying the data the menu needs, e.g. `SidePaneTarget::Heading { path: String, offset: usize }`. Keep the variant data minimal — path plus offset, not the whole node.

2. **Render menu items.** In `side_menu_items()` (or equivalent), add an arm for the new target variant returning `Vec<MenuItem>` with the actions that make sense (open heading, open note in new tab, open to right, copy path, rename, delete).

3. **Handle menu actions.** In `handle_side_menu_action()`, add match arms for the new action variants wired to workspace methods (e.g. `open_in_new_tab`, `open_file_to_right`, `reveal_offset`).

4. **Wire the row.** Pass a closure as the last argument to `tree_row(...)` / `list_row(...)` that calls `open_side_menu(position, target, cx)`. Capture any needed data (path, offset) before the closure; clone inside if the closure is called more than once.

5. **Open on right-click.** Import `MouseButton` and match `MouseButton::Right` in the row's mouse handler to call `open_side_menu`. Close the menu on mouse-down outside the menu bounds.

6. **Test.** Run `cargo test -p <crate>` then `cargo test --workspace`. The menu items appear in runtime state; no unit test covers click coordinates.

Pitfall: the closure passed to `tree_row` captures `this` (the workspace/view). If it captures a `String` path and runs more than once, clone the path inside the closure — a moved `String` can only be consumed once.

## 7a. State-based context menus on right-dock rows (Silica pattern)

When a right-dock pane (backlinks, outgoing links, tags, all properties, outline) needs a right-click context menu and the codebase has no `tree_row`/`list_row` target-enum seam, use the state-based pattern instead:

1. **Add state to the view/workspace.** `right_dock_context_menu: Option<String>` holding the path the menu was opened on, initialized to `None`.

2. **Right-click on the row sets state.** `.on_mouse_down(gpui::MouseButton::Right, move |_, _, cx| { ... })` captures `cx.entity()` and calls `entity.update(cx, |ws, cx| { ws.right_dock_context_menu = Some(path); cx.notify(); })`. Capture `cx.entity()` **before** the builder chain starts — a `let` between `.chain().chain()` links breaks the chain and won't compile.

3. **Render an overlay method.** `render_right_dock_context_menu(&mut self, theme, cx) -> Option<gpui::AnyElement>` returns `None` when state is `None`, otherwise builds an absolutely-positioned `div()` with `.absolute()`, `.left(px(x))`, `.top(px(y))`, menu items, and `.occlude()`. Add it via `.children(self.render_right_dock_context_menu(theme, cx))` on the root element.

4. **Menu items close state and act.** Each item's `.on_mouse_down(gpui::MouseButton::Left, move |_, _, cx| { ... })` sets state back to `None`, then dispatches (open file, copy path, etc.). `on_mouse_down` takes 3 args `(_, _, cx)` — there is no 4th `window` parameter on mouse handlers; key handlers take `(_, _, window, cx)`.

Pitfall: `open_file(path, subpath, cx)` takes `Option<Subpath>`, not `Option<bool>`. Pass `None` for no subpath; `Some(true)` is a type error.

Pitfall: `path` moved into `.on_click` cannot be reused by `.on_mouse_down`. Clone before each closure that consumes it: `let path_for_right_click = path.clone();` before the div chain, then `path_for_right_click.clone()` inside the right-click closure.

## 8. Inline editable labels and titles

When a label (file title, property key, heading) should become editable in place:

1. **Add an edit-state field.** `inline_title_edit: Option<String>` on the view struct, initialized to `None`.

2. **Click to start editing.** The static label's `.on_mouse_down(gpui::MouseButton::Left, ...)` sets `Some(name.clone())` and notifies.

3. **Edit via a method on the root div, not an inline closure.** Register `.on_key_down(cx.listener(Self::inline_title_key_down))` on the root div alongside other key handlers. The method gates on `self.inline_title_edit.is_some()`, calls `cx.stop_propagation()`, matches keys:
   - `Enter` → commit (emit rename/save event), take state to `None`
   - `Escape` → abandon, set state to `None`
   - `Backspace` → `text.pop()`
   - single char `s` → `text.push_str(s)`

Pitfall: an inline `.on_key_down` closure that captures `view` and mutates `view.read(cx).inline_title_edit` inside the closure fights the borrow checker and the `view` entity. A method on `Self` receiving `&mut self` avoids both.

Pitfall: when the label is also used as a clone source (e.g. `SharedString::from(name)` in both the editing and static arms), clone `name` for the static arm — `name` is moved into the editing arm's `Some(name.clone())`.

Pitfall: `rename_with_links` / `finish_rename` on `Workspace` should accept `Option<&mut Window>` so a reading view (no window) can trigger a rename with auto link-rewriting and no "Update links?" prompt.

## 11. Writing into a directory you do not trust

A vault is untrusted input: it can ship symlinks, junctions and directories that are swapped mid-operation. Three rules cover it.

- **Check-then-write is a race.** `path.starts_with(root)` followed by `std::fs::write` leaves a window where a component becomes a link. On Unix walk it with `openat` instead: open the root with `O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC`, `openat` each component with the same directory flags, and open the file with `O_NOFOLLOW`. Use `libc` directly; `std` has no no-follow-from-here open. Announce the fallback in a comment naming the ceiling, because there is no portable equivalent.
- **On Windows the fallback must refuse reparse points.** `file_type().is_symlink()` is false for a junction, yet a junction redirects a path exactly like a symlink and needs no elevation to create (`mklink /J`). Check `metadata.file_attributes() & 0x400` (`FILE_ATTRIBUTE_REPARSE_POINT`) in the non-Unix write path. A symlink-only check is a hole on the platform most likely to have one.
- **Saves go temp → `sync_all` → `rename`, plus a directory `sync_all`.** Truncating in place loses the note if the process dies mid-write. Rename cannot leave a half file. Preserve the existing file's mode when replacing it.
- **Recovery snapshot names need nanoseconds and a counter, not seconds.** `SystemTime::as_secs()` collides whenever two saves land in one second, and the second snapshot silently eats the first. Test it by writing the same note fifteen times in a tight loop and asserting the retained count.
- **Prove the refusal, do not just build the guard.** A security test that only asserts `is_ok()` on the happy path proves nothing about the hole. Build the hostile fixture (`std::os::unix::fs::symlink`, `mklink /J`) in a temp dir and assert the write is refused *and* the file behind the link is unchanged.

## references/

- `references/silica-backlog-verification.md` — the order that works for clearing a limitation backlog item in a GPUI app: audit the claim before implementing, dependency order, proving it in the built app, two-file honesty, badge verification, commit shape.

## 8. Audio/media playback with rodio

Use `rodio` for local audio file playback in GPUI views (e.g. `![[x.mp3]]` embeds). Do not add `rodio` unless the app has no existing media path.

1. **Add dependency.** Add `rodio = "0.16"` to workspace `[dependencies]` in the root `Cargo.toml`, then `rodio.workspace = true` in the consuming crate's `Cargo.toml`.

2. **Define the player struct.** Hold `_stream: OutputStream`, `handle: OutputStreamHandle`, `sink: Sink`, and `is_playing: bool`. Import only what you use — `rodio::{OutputStream, OutputStreamHandle, Sink}`; `Decoder` and `Source` are only needed if you decode sources manually.

3. **Use module-level static state for a single global player.** GPUI runs all event handlers on the main thread, so a single-window app can hold one player in `static mut AUDIO_PLAYER: Option<AudioPlayer> = None;`. This works when there is exactly one audio surface; it does not compose when several embeds each need their own player — for that, keep `Rc<RefCell<Option<State>>>` on the owning view and clone the `Rc` into the paint closure and click handler (see section 9). Either way, `render_block` receives `&Renderer<'a>` rather than `&ViewType`, so the view's own fields are not in scope from the render closure.

4. **Render play/pause glyph.** Read `is_playing` through `unsafe { AUDIO_PLAYER.as_ref().map_or(false, |p| p.is_playing) }` and render `⏸ ` or `▶ ` alongside the file name inside a clickable, bordered, rounded `div` with hover styling.

5. **Handle clicks.** Inside the `on_click` closure, use an `unsafe { ... }` block: if `AUDIO_PLAYER.as_mut()` is `Some`, toggle `sink.pause()`/`sink.play()` and flip `is_playing`; if `None`, create `OutputStream::try_default()`, `Sink::try_new(&handle)`, decode the file with `Decoder::new(file)`, append and play, then assign `AUDIO_PLAYER = Some(AudioPlayer { ... })`.

6. **Test.** Run `cargo check -p <crate>` — `unsafe static mut` access compiles without field-access errors inside `render_block`. Then run `cargo test -p <crate>` and `cargo test --workspace`.

Pitfall: `rodio::Sink` is not generic — use `Sink`, not `Sink<T>`. `OutputStreamHandle` has no `stream_id()` method.

Pitfall: file open and decode can fail silently — guard every step with `if let Ok(...)` and leave the player `None` on failure; the UI still shows the play button, it just does nothing.

Pitfall: `static mut` is sound here only because GPUI runs all event handlers on the main thread. If the app ever becomes multi-window or multi-threaded, replace the static with per-window state (e.g. a view field with `RefCell`).

## 8a. Video playback via the host's ffmpeg

Decoding video needs no Rust dependency when `ffmpeg` is on the path: spawn it once per file and read frames off its stdout.

```
ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate \
        -show_entries format=duration -of json <file>
ffmpeg -v error -re -i <file> -f rawvideo -pix_fmt rgba -s <w>x<h> -
```

- `-re` paces the decode to real time; reading exactly `w*h*4` bytes per frame then rendering gives backpressure pacing with no clock of your own. The write into the pipe is the frame timer.
- Cap the decode size (e.g. width ≤ 720, keeping aspect to even pixels) so a 4K file does not cost 33MB per frame.
- Drop the previous texture with `App::drop_image` inside `view.update(cx, ...)` — that is the only place `&mut App` exists.
- Probe at open for size/rate/duration; a missing `ffmpeg` or `ffprobe` must fall back to the system player rather than fail.
- Seeking = kill the decoder and respawn with `-ss <seconds>`; it is not worth a persistent seek if the feature only needs play/pause.
- Restarting a finished file: if `at >= duration - 0.05`, a play click starts at `0.0`. Toggling `playing` while `at == duration` looks like a dead button.
- **Audio is optional:** a second ffmpeg process decodes the soundtrack as f32le stereo PCM at 44.1 kHz (`-vn -f f32le -ar 44100 -ac 2 -`) and each chunk is appended to a rodio `Sink` as a `PcmSource`. Without `rodio` or an audio device, video still plays silently — spawn the audio decoder lazily and guard every append so a missing sink never kills the frame loop.
- **Seeking UI:** skip-back/skip-forward buttons (±10 s) on the player bar are more reliable than pixel-accurate bar clicking; they call the existing seek handler with `(at ± 10).clamp(0, duration) / duration`. Do not add a progress-bar click unless you can read pointer position from a mouse event.
- Keep the frame decode and the audio decode in separate `Task`s on the background executor; the audio `Sink` lives on the main thread and appends chunks as they arrive. `drop(sink)` on teardown stops playback; `sink.stop()` is unnecessary.

Video stays silent unless the audio decoder is spawned — say so in the docs rather than implying sound.

## 8. Native menu bars, and settings that only one platform can honour

`App::set_menus(Vec<Menu>)` exists, and only the macOS backend draws from it — it builds an `NSMenu` and installs it as the application menu. The Linux and Windows backends accept the same list and paint nothing, because neither has a system menu bar to hand it to and the app draws its own menus in the window. Read the platform behaviour off `gpui_linux`/`gpui_macos` under the gpui checkout before promising a menu bar.

- **`MenuItem::action` takes a concrete `Action`, not a command id.** Declare `actions!` or a struct implementing `Action`, carry the id inside it (`RunCommand { id: String }`), and dispatch onto the app's existing registry. Do not special-case menu execution — routing every entry through the same dispatcher the shortcuts use is what guarantees the menu cannot offer something the palette does not.
- **Build the item list from ids the registry actually knows,** dropping unknown ones: `registry.get(id)?` then `MenuItem::action(entry.name.clone(), RunCommand { id })`. A menu full of items that do nothing is worse than a short one.
- **Split `build(&registry) -> Vec<Menu>` out of `apply(state, cx)`** so the list shape is unit-testable without a window, and so a Mac build's list can be asserted on Linux.
- **Clear the menus when the setting is off** (`set_menus(Vec::new())`) rather than leaving a stale bar.
- **When a setting can only work on one platform, say so in the row's own description** — macOS gets the system menu bar; Linux and Windows draw menus in the window, so this changes nothing there. A row that promises a menu bar on Linux is lying on the platform most users run.

## 8b. Interface language with an English fallback

A translation table is cheap; translating everything is not. Design for a partial locale:

- A `Locale` enum plus `from_code(&str)`, one lookup function `t(key) -> &str` that returns the English original for any key the locale has not filled.
- `COVERED` (the keys this locale actually translates) so a test can assert the table is complete, and a loanword exemption list for entries that are legitimately identical across languages — an "all translations must differ" assertion fails on borrowed terms.
- Store the code in the app config (`locale: Option<String>`) and apply it inside `apply_app_config`, so it lands at startup *and* on every write; the Settings dropdown then needs no extra wiring.
- Route the chrome through `t()` at the point of rendering (tab names, group headings, tag strings). Translations embedded in a config default cannot follow a locale change without a restart.

## 9. Renderer wrapper field access

In GPUI `impl Render for ViewType` blocks, `self` inside `render_block` or similar inner methods may be `&Renderer<'a>` (a wrapper), not `&ViewType` itself. Access inner view fields through the wrapper's view field (e.g. `self.view.audio_player`), not directly as `self.audio_player`. The compiler error names the wrapper type and lists available fields — read the field list in the error message rather than guessing.

Pitfall: `self.audio_player` fails with `unknown field` inside `render_block`; use `self.view.audio_player` (or whatever the wrapper exposes). The field name is in the compiler's `available fields are:` note.

Pitfall: threading a field through `Renderer` (adding it to the wrapper struct, its constructor, and every call site) is invasive for state used by a single embed type. For such cases, use a module-level `static mut` instead (section 8) — GPUI runs all handlers on the main thread, so `unsafe` static access is sound.

Pitfall: `static mut` is for one global player and does not compose when several embeds across views each need independent state. Hold `Rc<RefCell<Option<State>>>` on the owning view instead and clone the `Rc` into both the paint closure and the click handler — paint runs through `&self`, clicks need mutation, and the shared cell bridges them without threading a field through the wrapper. Keep the child in `Option` and `take()` it for exclusive use, returning it afterwards; borrow it only for the few lines that read it, or the next `borrow_mut` in the same call panics.

Pitfall: call `ensure_*`/lazy-load work before `self.some_field.as_ref()?` in the same function — a helper taking `&mut self` while an earlier immutable borrow is live is a borrowck error, and the error points at the `?` line rather than the real ordering.

## 10. Plugin compatibility host for Obsidian plugins

When a GPUI app wants to run existing plugins from another app's ecosystem (e.g. Obsidian's `.obsidian/plugins/`), classify before loading, sandbox per-plugin, and expose only a narrow app shim — never the DOM, Node, or Electron.

**Classification tiers** (decide once at scan time, never at load time):

- **Native** — plugin targets the app itself (marker file `silica.json` in its folder). Runs in-process, no bridge, no sandbox.
- **Compat** — JavaScript that touches only `app` and the vault index. One QuickJS runtime per plugin via `rquickjs`, heap capped, load/call deadlines enforced. Runs off the paint path.
- **Refused** — needs Electron (`isDesktopOnly`), Node modules (`require("fs")`), CodeMirror, or DOM (`createElement`, `document.`, `innerHTML`, …). Recorded with a reason, never half-loaded.

Read `manifest.json` plus a bounded prefix of `main.js` (first ~64KB is enough to find `require("…")` and `document.` calls). Do not walk the whole `plugins/` tree. A `silica.json` marker wins over everything else.

**App shim boundary** — expose `__silica_raw_*` globals from Rust, one per capability, each closing over a per-plugin `Shared` state (vault root, data path, id, file list, notices, active file, open note, post-processor registrations). The shim never exposes the filesystem directly:

- `__silica_raw_vault_read/write/append/create/delete/rename` — path-resolve inside the vault, refuse `..`, refuse writing the note open in the editor, writes mark the file list stale.
- `__silica_raw_meta_cache` — answer from the parse index the reader already built; plugins asking for `metadataCache` get the cached one, not a recompute.
- `__silica_raw_post_processor(order, key)` — store `{order, callback}` entries in per-plugin `Shared` state; `registerMarkdownPostProcessor` classifies as Compat (not Dom-refused) because the host stores and can run them. `PluginHost::run_post_processor(key)` runs a stored callback bounded by `CALL_DEADLINE`. `live::run_all_post_processors()` iterates every loaded host and runs every registered post-processor, returning the count that ran — call it from the reading view's `RBlock::Html` render arm as the render-pass hook. The DOM element is not yet available to a native renderer, so the callback receives no element; the hook is in place for when a render-pass DOM proxy exists.
- `__silica_raw_files` — list vault files, re-walked when stale.

**Registration flow** — the shim binds callbacks via `__silica_bind(fn)` into a key→closure map. The plugin's `main.js` runs, `onload()` calls `addCommand`/`addRibbonIcon`/`addSettingTab`/`registerMarkdownPostProcessor`/`loadData`/`saveData`, which push into `__silica_registrations`. `__silica_take()` returns all registrations as JSON once. `__silica_run(key, value)` runs a stored callback by key, bounded by the call deadline.

**Host lifecycle** — one QuickJS `Runtime` + `Context` per plugin. QuickJS contexts are not `Send`, so hosts live thread-locally on the app thread (a `thread_local!` store keyed by vault root). `ensure(vault, config_dir, registry)` loads every enabled compat plugin on first access and caches it; `run(id)` dispatches a command id to the owning host; `run_post_processor(key)` runs a post-processor callback. Loading is bounded by a heap limit and deadlines; a looping or throwing plugin stops itself and reports a `failure` reason instead of crashing the app.

**Settings UI** — community plugin toggles are live, not `.not_yet()`. Flipping one rewrites `community-plugins.json` for the next open. The host loads when the Settings tab or command palette is first opened, both on the app thread where QuickJS contexts can be created.

**Open-note guard must be set at call time, not host-construction time.** Hosts are built before any note is open, so a guard field captured at construction is `None` for the whole session and the write succeeds. Add `PluginHost::set_open_note(path)` and call it immediately before `run_command`, then cover it with a test that opens a note and asserts the command is refused — the unit test on the host alone will pass while the real app is wide open.

**Testing** — end-to-end test with a temp vault, a plugin `manifest.json` + `main.js`, and the QuickJS host. Assert commands register with correct ids/names/callbacks, ribbon items store icon+title, settings tabs produce declarative rows, vault writes land on disk (`data.json`, created files), metadata cache returns Obsidian's shape (`links`, `embeds`, `headings`, `tags`), sandboxing refuses path traversal and open-note writes, and an `onload` that throws records `failure` instead of crashing.

**Native plugin path** — `silica.json` is detected and classified as `Tier::Native` in the registry scan. The `Plugin` trait (`id`, `name`, `commands`, `run_command`) is defined in `crates/silica-plugins/src/native.rs`. `register_native` registers plugins globally; `live::run` checks native plugins first (they run without a vault loaded), then falls through to compat hosts. The command palette lists native plugin commands alongside compat plugin commands. Load native plugins into each vault session via `live::ensure()`'s `native` field when a plugin actually needs per-vault state.
