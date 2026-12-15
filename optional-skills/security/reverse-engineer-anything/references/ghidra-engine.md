# Ghidra as REA's native engine

REA only orchestrates. Native ELF/PE questions (`inspect`, `decompile`, xrefs) resolve through a provider, and on Linux the only free one is Ghidra. Without it every native call returns `provider_unavailable` with `candidate_ids [ghidra, hopper, ida, kuna]` and `ghidra: not_configured`.

## Provider candidates are not installable packages

`hopper`, `ida`, `kuna`, `native-macos` are names compiled into the `rea-agents` npm package. There is no delete, purge, or flag that removes them from the candidate list — do not spend time hunting one. Pin the engine instead, in the environment REA inherits:

```
REA_ANALYSIS_PROVIDER=ghidra
```

That stops probing of macOS-only and paid providers, which is the whole outcome deleting them would have bought.

## Install with pacman, not the GitHub zip

`github.com/NationalSecurityAgency/ghidra` release zips (~540 MB) die mid-transfer on a lossy link (`curl: (92) HTTP/2 stream 1 reset by server`), and an extracted zip still needs a JDK wired by hand. The distro package pulls the JDK and lands in `/opt`:

```
sudo pacman -S --needed ghidra jdk21-openjdk
```

`jdk21-openjdk` is required — Ghidra 12.x rejects older JREs (`jre-openjdk-headless` is not enough). On a link that stalls `pacman`'s own downloader, use the fetch-then-`pacman -U` recipe in the `arch-pkg-upgrade` skill.

## Wire the environment

REA reads these from its own process, so they must be set before it starts — both a shell profile for interactive use and a non-fish path for services/cron:

```fish
# ~/.config/fish/conf.d/ghidra.fish
set -gx GHIDRA_INSTALL_DIR /opt/ghidra
set -gx JAVA_HOME /usr/lib/jvm/java-21-openjdk
set -gx REA_ANALYSIS_PROVIDER ghidra
```

```sh
# /etc/profile.d/ghidra.sh — same three exports for sh/bash/CI
```

`GHIDRA_INSTALL_DIR` must point at the extracted release directory (`/opt/ghidra` holds `support/analyzeHeadless`), not at `/usr/share/ghidra`.

## Verify before trusting it

```
rea inspect /usr/bin/ls --format json
```

Success looks like `upstream_analysis_profile.provider.id: ghidra`, a version, and populated counts in `normalized_result` (`procedure_count`, `string_count`, `segment_count`, `segments`). `/usr/bin/ls` on a stripped distro build yields roughly 500–600 procedures, 500+ strings, 30 segments. First call is slow (~1–2 min) because Ghidra imports and analyses the binary; later calls on the same file are not cached.

## Ephemeral analysis mode

REA drives Ghidra through `analyzeHeadless` in `ephemeral-source-immutable` mode: the project database is discarded when the call returns. Consequences:

- One-shot questions only — overview, strings, segments, a single decompile you can specify up front.
- Nothing survives to the next call, so interleaved `decompile` → read xref → decompile never works over the CLI. Those flows need the REA MCP session tools registered temporarily.
- Budget the parse cost per call; a large binary is minutes each time, not once.

## Resource ceiling

Ghidra's JVM wants 2–3 GB. Keep heap capped (`-Xmx3g` in a launch script) and do not run a large import while a local 4B-class model is resident — RAM, not disk, is the binding constraint on a 14 GB laptop. Ghidra + JDK cost ~725 MB of disk; that install is the one runtime worth keeping on the system SSD, since the provider expects a stable absolute path.
