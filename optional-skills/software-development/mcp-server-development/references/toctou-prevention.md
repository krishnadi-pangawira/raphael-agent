# TOCTOU prevention: O_NOFOLLOW vs handle-based access

## Problem

A path is validated (canonicalized, checked against a root, symlink refused) and then opened. Between validation and open, a hostile process can replace the path or a parent component with a symlink/junction, redirecting the operation outside the intended directory.

## Defense on Unix

Open the final file component with `O_NOFOLLOW`:

```rust
use std::os::unix::fs::OpenOptionsExt;
let mut opts = std::fs::OpenOptions::new();
opts.read(true).custom_flags(libc::O_NOFOLLOW);
opts.open(&file)?;
```

`O_NOFOLLOW` makes `open()` fail if the final component is a symlink, so a link planted after validation cannot redirect the read.

## Limitations

- `O_NOFOLLOW` only protects the final component, not parent directories. A symlinked parent directory can still redirect the operation.
- Windows has no `openat`/`O_NOFOLLOW` equivalent in std. Handle-based directory operations are required for full protection there.

## When handle-based access is needed

For full TOCTOU resistance on Windows (or parent-directory protection on Unix), open and validate parent directories through handles, then perform file operations through those validated handles. This requires Windows handle-based file APIs beyond std.