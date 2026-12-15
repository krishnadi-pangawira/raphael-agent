---
title: "Rust Crate Development — Develop Rust crates within the Silica workspace"
sidebar_label: "Rust Crate Development"
description: "Develop Rust crates within the Silica workspace"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Rust Crate Development

Develop Rust crates within the Silica workspace.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/rust-crate-development` |
| Path | `optional-skills/software-development/rust-crate-development` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `rust`, `crate`, `silica`, `porting`, `testing` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Rust Crate Development

## When to Use

Use this skill when creating or modifying Rust crates within the Silica workspace — adding new crates, porting source code from another project, or changing crate structure (workspace members, dependencies, module declarations).

## Procedure

1. **Create crate source files via `cp` from the source project, never via `write_file`.** `write_file` serializes content as JSON, which escapes backslashes — Rust regex patterns like `\w`, `\b`, `\[` arrive mangled and fail to compile. Copy the file directly, then adapt in place.

2. **Convert a single-file module to a directory when it grows submodules.** `file.rs` → `file/mod.rs` + `file/sub.rs`: move the file content into `mod.rs`, create `sub.rs` for the split-out code, and delete the old `file.rs`. Git will detect the rename if you `git add` both paths together.
3. **Declare `pub mod` for every submodule in its parent `mod.rs`.** A missing `pub mod` leaves the module invisible to the crate root and to compilation. Declare all modules before referencing their types from other modules.

3. **Place inner doc comments (`//!`) only before items, never before attributes.** A `//!` comment directly above `#[derive(...)]` triggers E0753 ("expected outer doc comment"). Convert `//!` to `///` when annotating a struct/enum, or move the comment above the item it documents.

4. **Put unit tests in `#[cfg(test)] mod tests` inside `lib.rs`, not in separate `tests/` files.** Integration tests under `tests/` compile against the public crate API and cannot resolve internal crate-root re-exports like `crate::highlight` or `crate::Paint`. Inline tests with `use super::*` work correctly.

5. **Add the crate to root `Cargo.toml` members and any new dependencies to workspace dependencies.** `cargo check --workspace` must pass; CI blocks on `cargo clippy --all-targets -D warnings` and `cargo fmt --check`.

6. **Verify with `cargo test -p <crate>`, `cargo clippy -p <crate> -- -D warnings`, and `cargo fmt -p <crate> -- --check` before declaring the crate done.**

## Pitfalls

- JSON escaping corrupts regex backslashes — copy source files instead of `write_file` — because `write_file` serializes content as JSON and escapes backslashes that Rust regex patterns depend on.
- `//!` before `#[derive]` triggers E0753 — because inner doc comments annotate items, not attributes.
- `tests/` integration tests can't see crate-root re-exports — because integration tests compile as separate crates against the public API, not internal re-exports.
- Missing `pub mod` makes a module invisible — because Rust requires explicit module declarations; source files are not auto-discovered.
- Public API items that are not yet wired up trigger `dead_code` clippy warnings — because `pub` items in a module are considered unused until the module's functions are called from the crate root. Add `#![allow(dead_code)]` at the top of the new module until its items are wired in.

## Gotchas

- `fancy-regex` is the dependency for highlight-style crates — Prism patterns need lookahead/lookbehind that `regex` lacks.
- Token names are the Obsidian compatibility surface — preserve Prism token names exactly when porting grammars, per `docs/silica/Specification.md`.

## Verification

Run all three checks after any crate change:

- `cargo check -p <crate>` — compiles
- `cargo test -p <crate>` — tests pass
- `cargo clippy -p <crate> -- -D warnings` — clean
- `cargo fmt -p <crate> -- --check` — formatted

Then `cargo check --workspace` to confirm nothing else broke.
