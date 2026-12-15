---
title: "Mcp Server Development — Develop, modify, and secure MCP servers"
sidebar_label: "Mcp Server Development"
description: "Develop, modify, and secure MCP servers"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Mcp Server Development

Develop, modify, and secure MCP servers.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/mcp-server-development` |
| Path | `optional-skills/software-development/mcp-server-development` |
| Version | `1.0.0` |
| Author | lw-xiong, Ciel, Contributors, Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `mcp`, `security-hardening`, `rust`, `http-client`, `file-access` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# MCP Server Development

Use when developing, modifying, or securing an MCP (Model Context Protocol) server.

## Trigger

Any task that changes an MCP server's request handling, file access, TLS/HTTPS connectivity, or authentication behavior — including audit remediation on MCP tools.

## When to Use

- An independent audit lists MCP server findings (file access, TLS, timeouts, auth headers).
- You are changing how an MCP server reads files, connects to endpoints, or constructs request headers.
- A security review flags digest memory use, symlink races, or missing connection timeouts.

## Procedure

### 1. Read the audit finding and map it to code

Read the finding, identify the exact file and function, then read the current implementation before changing anything.

- **HTTP connections** → `crates/.../http.rs` (request building, transport)
- **File access** → `crates/.../tools.rs` (digest/read tools), `crates/.../vault.rs` (vault writes)
- **Config defaults** → `crates/.../model.rs` or equivalent config struct

### 2. Enforce byte caps during reads, not after

When reading files for a tool (digest, cat, etc.):

- Use fixed-size chunk reads (e.g. 8 KiB buffer), never `read_to_end` or `read_line` on untrusted input.
- Cap each `read` call to the remaining byte allowance so one call cannot allocate past the cap.
- Enforce the output limit even on the first matching line: truncate oversized lines to `max` bytes and stop reading.
- For tail mode, `seek` to `len.saturating_sub(max)` and `take(max).read_to_end()` instead of reading the whole file.

**Why:** `read_line()` allocates an entire line into memory; one line without newlines can exceed any configured limit. `read_to_end()` on a huge file exhausts memory.

### 3. Open files without following symlinks (TOCTOU prevention)

On Unix, open the final file component with `libc::O_NOFOLLOW` via `OpenOptions::custom_flags()`:

```rust
use std::os::unix::fs::OpenOptionsExt;
let mut opts = std::fs::OpenOptions::new();
opts.read(true).custom_flags(libc::O_NOFOLLOW);
opts.open(&file)?;
```

Then check `metadata().file_type().is_file()` and reject non-regular files (FIFOs, sockets, devices).

**Why:** A hostile process can replace a checked path with a symlink between the `digest_path` canonicalization check and the `open()` call. `O_NOFOLLOW` makes the open fail on a symlink instead of following it.

### 4. Apply timeouts to the TCP connection, not just read/write

Use `TcpStream::connect_timeout(&addr, timeout)` resolved through `ToSocketAddrs`:

```rust
use std::net::{TcpStream, ToSocketAddrs};
let addr = (host.as_str(), port).to_socket_addrs()?.next()
    .ok_or_else(|| format!("no address for {address}"))?;
let stream = TcpStream::connect_timeout(&addr, timeout)?;
```

**Why:** `set_read_timeout`/`set_write_timeout` only apply after the connection is established. `connect()` without a timeout can hang indefinitely on an unreachable host.

### 5. Extract request head construction to a testable function

Don't build HTTP request heads inline in `request()`. Extract a `build_head()` function so tests can verify header construction:

- `Authorization` must be its own CRLF-terminated header line before `Content-Type` on authenticated POST requests.
- The bearer token value must actually be sent (never redacted as `***`).
- Each header line ends with `
`; the head ends with an extra `
`.

**Why:** Without CRLF after `Authorization`, `Content-Type` merges onto the same line and produces a malformed HTTP header.

### 6. Default file access to a restricted root

When a tool reads files (e.g. `llm_digest`), default the permitted root to a bounded directory (e.g. `<cwd>/digest`) and require explicit configuration to broaden it. Never ship an unrestricted mode.

**Why:** An AI agent with tool access can read any file the OS account can reach; the default must be bounded.

## Always-on rules

- CI blocks on `cargo clippy --all-targets -D warnings`; no unused imports, no needless borrows.
- Every new technique or fix gets a regression test (long lines, no-newline files, exact limits, authenticated GET/POST headers, non-regular file rejection).
- Commit security fixes as separate conventional commits (`fix(security): ...`) and push to `origin/main`.
- Do not cheat clippy with `#[allow]` or `continue-on-error: true`.

## Pitfalls

- `read_line()` allocates the whole line → use fixed-size `read()` chunks instead.
- `read()` can read past the byte cap → limit each read to the remaining allowance.
- `TcpStream::connect()` without timeout can hang → use `connect_timeout()`.
- `Authorization` header without CRLF → merges into `Content-Type`, producing invalid HTTP.
- Bearer token redacted as `***` → the token is never actually sent.
- `native-tls` vs `rustls`: prefer `native-tls` for blocking clients (OS trust store, no async runtime, simpler API).

## References

- `references/native-tls-vs-rustls.md` — TLS crate choice for blocking HTTP clients
- `references/toctou-prevention.md` — O_NOFOLLOW vs handle-based file access patterns
