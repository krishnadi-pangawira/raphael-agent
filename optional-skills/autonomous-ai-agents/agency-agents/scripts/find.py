#!/usr/bin/env python3
"""Find an agency-agents persona. Stdlib only.

  find.py --list              divisions + counts
  find.py <keyword...>        search name/description/body
  find.py --division security
  find.py --show <slug>       print the persona file
"""
import argparse
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "agents"))


def front(text: str):
    m = re.match(r"---\n(.*?)\n---", text, re.S)
    meta = {}
    if m:
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            k = k.strip()
            if k and v:
                meta[k] = v.strip().strip('"').strip("'")
    return meta


def personas():
    for div in sorted(os.listdir(ROOT)):
        d = os.path.join(ROOT, div)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not f.endswith(".md"):
                continue
            p = os.path.join(d, f)
            try:
                text = open(p, encoding="utf-8").read()
            except OSError:
                continue
            meta = front(text)
            yield {
                "slug": f[:-3],
                "division": div,
                "name": meta.get("name", f[:-3]),
                "description": meta.get("description", ""),
                "path": p,
                "text": text,
            }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("keywords", nargs="*")
    ap.add_argument("--division")
    ap.add_argument("--show")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--limit", type=int, default=20)
    a = ap.parse_args()

    if a.show:
        for p in personas():
            if p["slug"] == a.show or p["slug"].endswith(a.show):
                print(p["text"])
                return 0
        print(f"no persona '{a.show}'", file=sys.stderr)
        return 1

    if a.list:
        counts = {}
        for p in personas():
            counts[p["division"]] = counts.get(p["division"], 0) + 1
        for div, n in sorted(counts.items()):
            print(f"{div:22} {n}")
        print(f"{'TOTAL':22} {sum(counts.values())}")
        return 0

    words = [w.lower() for w in a.keywords]
    hits = []
    for p in personas():
        if a.division and p["division"] != a.division:
            continue
        hay = f"{p['slug']} {p['name']} {p['description']}".lower()
        if words and not all(w in hay for w in words):
            continue
        hits.append(p)

    if not hits:
        print("no match", file=sys.stderr)
        return 1
    for p in hits[: a.limit]:
        print(f"{p['division']}/{p['slug']}\n  {p['name']} — {p['description'][:150]}\n  {p['path']}")
    if len(hits) > a.limit:
        print(f"... {len(hits) - a.limit} more (--limit)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
