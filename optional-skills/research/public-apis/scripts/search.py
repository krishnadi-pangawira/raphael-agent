#!/usr/bin/env python3
"""Search the public-apis catalogue (cached 24h). Stdlib only."""
import argparse
import http.client
import os
import re
import sys
import time
import urllib.request

URL = "https://raw.githubusercontent.com/public-apis/public-apis/master/README.md"
CACHE = os.path.expanduser("~/.raphael/cache/scratch/public-apis-README.md")
TTL = 24 * 3600


def readme() -> str:
    fresh = os.path.exists(CACHE) and time.time() - os.path.getmtime(CACHE) < TTL
    if not fresh:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        req = urllib.request.Request(URL, headers={"User-Agent": "raphael"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
        except http.client.IncompleteRead as e:  # flaky truncation: keep the partial
            raw = e.partial
        data = raw.decode("utf-8", "replace")
        with open(CACHE, "w", encoding="utf-8") as f:
            f.write(data)
    with open(CACHE, encoding="utf-8") as f:
        return f.read()


def rows(text: str):
    """Yield (category, name, desc, auth, https, cors) from the catalogue tables."""
    cat = ""
    for line in text.splitlines():
        if line.startswith("### ") and not line.startswith("### APIs"):
            cat = line[4:].strip()
            continue
        if not line.startswith("|") or "---" in line:
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5:
            continue
        name = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", cells[0])
        if name.lower() in ("api", ""):
            continue
        yield (cat, name, cells[1], cells[2], cells[3], cells[4])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("query", nargs="*", help="keywords (all must match)")
    ap.add_argument("--free", action="store_true", help="only Auth=no")
    ap.add_argument("--list-categories", action="store_true")
    ap.add_argument("--limit", type=int, default=25)
    a = ap.parse_args()

    data = readme()
    if a.list_categories:
        cats = sorted({c for c, *_ in rows(data) if c})
        print("\n".join(cats))
        return 0
    if not a.query:
        ap.error("give keywords, --free, or --list-categories")

    words = [w.lower() for w in a.query]
    hits = []
    for cat, name, desc, auth, https, cors in rows(data):
        hay = f"{cat} {name} {desc}".lower()
        if not all(w in hay for w in words):
            continue
        if a.free and auth.lower() != "no":
            continue
        hits.append((cat, name, desc, auth, https, cors))

    if not hits:
        print("no match", file=sys.stderr)
        return 1
    shown = 0
    lastcat = None
    for cat, name, desc, auth, https, cors in hits:
        if shown >= a.limit:
            print(f"... {len(hits) - shown} more (--limit)")
            break
        if cat != lastcat:
            print(f"\n## {cat}")
            lastcat = cat
        print(f"{name} | {desc} | {auth} | HTTPS {https} | CORS {cors}")
        shown += 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
