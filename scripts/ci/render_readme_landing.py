#!/usr/bin/env python3
"""Render the README-only landing branch from main's README.md.

GitHub always renders the README after the root file listing, so the repository's default
branch carries just README.md with its relative links pointed at main. main holds the code.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

REPO = "lw-xiong/raphael-agent"
BRANCH = "readme"
ROOT = Path(__file__).resolve().parents[2]
README = ROOT / "README.md"

_LINK = re.compile(r"(\]\(\s*)(?![a-z]+:|#|/)([^)\s]+)(\s*\))", re.IGNORECASE)
_IMG = re.compile(r'(<img[^>]*\bsrc=")(?![a-z]+:|//|data:|/)([^"]+)(")', re.IGNORECASE)
_HREF = re.compile(r'(<a[^>]*\bhref=")(?![a-z]+:|//|#|/)([^"]+)(")', re.IGNORECASE)


def rewrite(text: str) -> str:
    def link(match: re.Match) -> str:
        target = match.group(2)
        path, sep, anchor = target.partition("#")
        if path.startswith("../") or not Path(ROOT / path).exists():
            return match.group(0)
        return f"{match.group(1)}https://github.com/{REPO}/blob/main/{path}{sep}{anchor}{match.group(3)}"

    def img(match: re.Match) -> str:
        path = match.group(2)
        return f"{match.group(1)}https://raw.githubusercontent.com/{REPO}/main/{path}{match.group(3)}"

    return _HREF.sub(link, _IMG.sub(img, _LINK.sub(link, text)))


def git(*args: str, input_text: str | None = None) -> str:
    result = subprocess.run(["git", *args], cwd=ROOT, input=input_text, text=True,
                            capture_output=True, check=True)
    return result.stdout.strip()


def main() -> int:
    content = rewrite(README.read_text(encoding="utf-8"))
    blob = git("hash-object", "-w", "--stdin", input_text=content)
    # .github rides along so Actions can still list and dispatch every workflow from the default branch.
    github_tree = git("rev-parse", "HEAD:.github")
    tree = git("mktree", input_text=f"040000 tree {github_tree}\t.github\n100644 blob {blob}\tREADME.md\n")
    commit = git("-c", "user.name=github-actions[bot]", "-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com",
                 "commit-tree", tree, "-m", "docs: README landing view (generated from main)")
    git("push", "--force", "origin", f"{commit}:refs/heads/{BRANCH}")
    print(f"pushed {BRANCH} ({commit[:12]})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
