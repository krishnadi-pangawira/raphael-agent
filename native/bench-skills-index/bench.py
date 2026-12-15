#!/usr/bin/env python3
"""Python twin of bench-skills-index/src/main.rs — same walk, same 8KB head read,
same frontmatter extraction. Used for the native-vs-Python hot-path comparison."""
import os
import sys
import time


def frontmatter(path: str):
    try:
        with open(path, "rb") as f:
            head = f.read(8192)
        s = head.decode("utf-8", "replace")
        lines = s.splitlines()
        if not lines or lines[0] != "---":
            return None
        name = desc = ""
        for l in lines[1:]:
            if l.startswith("---"):
                break
            if l.startswith("name:"):
                name = l[5:].strip()
            elif l.startswith("description:"):
                desc = l[12:].strip()
        return (name, desc)
    except OSError:
        return None


def main():
    root = sys.argv[1]
    t0 = time.perf_counter()
    files = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for fn in filenames:
            if fn.endswith(".md"):
                files.append(os.path.join(dirpath, fn))
    n = 0
    scanned = 0
    for f in files:
        if frontmatter(f) is not None:
            n += 1
        try:
            scanned += os.path.getsize(f)
        except OSError:
            pass
    dt = (time.perf_counter() - t0) * 1000
    import resource

    rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(
        f"python: files={len(files)} indexed={n} scanned_bytes={scanned} "
        f"elapsed_ms={dt:.1f} peak_rss={rss_kb}"
    )


if __name__ == "__main__":
    main()
