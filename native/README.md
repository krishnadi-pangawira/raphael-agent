# `native/` — Rust hot paths for the Raphael body

Rust crates that take over the mechanical hot paths of the Python harness. Each crate is
independently buildable and independently skippable: the Python side always keeps a working
fallback, so a checkout with no cargo registry (offline) still runs.

Run the gate from the repository root:

```bash
bash native/verify.sh
```

It builds and tests everything that can build offline and reports the rest as `SKIP` with the
reason (a missing crate in the local registry). Exit status is non-zero only on a real failure.

## Crates

| Crate | Kind | What it does |
|---|---|---|
| `governance-engine` | cdylib + bin | Deterministic action classifier for `approvals.mode: governance`. Zero dependencies; `raphael/governance.py` loads `libraphael_governance.so` through `ctypes` (C ABI `raphael_govern_classify`) and falls back to an identical pure-Python classifier. |
| `skills-index` | lib + bin | Walks the skill trees, reads the head of each `SKILL.md`, parses frontmatter, prints the index as JSON. `raphael/skills.py::native_skill_heads` uses it; Python does the same work when the binary is absent. |
| `capability-index` | lib + bin | One scan over skills, plugins, MCP servers and connectors → the inventory the desktop shell renders. |
| `bench-skills-index` | bin | Fair native-vs-Python benchmark for the skills-index scan (same inputs, same parsing). |

## Rules

- **Offline is a supported state.** `CARGO_NET_OFFLINE=true` is the default in `verify.sh`; a
  missing crate must degrade to `SKIP`, never to a failed gate.
- **The Python fallback is not optional.** Every accelerator checks for its binary and computes
  the same result in Python when it is missing. Output must be byte-identical either way.
- **Zero or near-zero dependencies.** `governance-engine` is `std` only; `skills-index` uses
  `serde`/`serde_json`. Crates that pull a large tree are the ones marked `SKIP`.
- **Build output is ignored.** `native/*/target/` is in `.gitignore`.
