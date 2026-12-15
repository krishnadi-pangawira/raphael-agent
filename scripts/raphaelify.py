"""Re-apply the Raphael rename to an upstream hermes-agent tree.

Upstream ships ``hermes`` names; this fork says Raphael everywhere the product names
itself. Run after every rebase so new upstream files come back into the same shape:

    python3 scripts/raphaelify.py             # apply
    python3 scripts/raphaelify.py --check     # report only, exit 1 if anything to do

Rules, applied in order: module/package names, then HERMES_* env vars, then
~/.hermes paths, then prose, then file and directory names.

What is protected (never renamed) is derived from the text itself: every
``github.com/<owner>/<repo>`` URL keeps its real owner and repo name, because
those point at other people's repositories (and at upstream). Third-party
package names and service hosts are protected explicitly. Everything after the
repo part of a URL still gets renamed, so upstream's own source paths inside a
link stay valid.

The ``hermes_agent/compat`` package is upstream's legacy-name layer: its whole
job is to answer imports of OLD module names (which were hermes names). Its
``MOVES`` keys therefore stay hermes-named; only its current-name values are
rewritten.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ANYWHERE_SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", ".raphael", ".mypy_cache",
    ".pytest_cache", ".ruff_cache", "htmlcov", "site-packages", "target", ".fast",
    "vendor",
}
# Only the top-level generated trees, not every directory that happens to be
# called "build" (scripts/build/ is source).
TOP_SKIP_DIRS = {"release", "dist", "build", ".next", "node_modules"}
SKIP_FILES = {
    "uv.lock", "package-lock.json", "pnpm-lock.yaml", "yarn.lock", "Cargo.lock",
    "FORK.md", "raphaelify.py",
}
TEXT_EXT = {
    ".py", ".md", ".yaml", ".yml", ".toml", ".json", ".jsonl", ".txt", ".sh", ".fish", ".ts",
    ".tsx", ".mts", ".js", ".jsx", ".css", ".html", ".jinja", ".j2", ".cfg", ".ini", ".service",
    ".spec", ".cff", ".rst", ".mdx", ".nix", ".tsv", ".bat", ".ps1", ".mjs", ".cjs", ".env",
    ".example", ".rs", ".h", ".hpp", ".c", ".cc", ".cpp", ".m", ".mm", ".swift",
    ".xml", ".plist", ".manifest", ".svg", ".tmpl", ".cs", ".cts", ".desktop", ".sql",
    ".proto", ".gradle", ".kts", ".go", ".rb", ".php", ".lua", ".java", ".kt",
}
# Text files that have no suffix (or a suffix nobody would guess). Git ignores
# these when listing "text", but they carry paths and env names like any other.
TEXT_NAMES = {
    "Dockerfile", ".dockerignore", ".gitignore", ".gitattributes", ".npmrc",
    "justfile", "hook-just", "Makefile", "CODEOWNERS", "Procfile",
}

# Explicit protections: real third-party packages and service hosts, plus the
# upstream product identity that must keep resolving.
STATIC_PROTECT = (
    "hermes-agent.nousresearch.com",
    "hermes-assets.nousresearch.com",
    "hermes-releases",
    "nousresearch/hermes-sandbox",
    "hermes.fly.dev",
    # The upstream repository slug, bare (no `github.com/` prefix): install scripts
    # match it in regexes, the updater builds API/raw URLs from it, and the Docker
    # image is published under it. Rewriting it points every update at a repo that
    # does not exist.
    "nousresearch/hermes-agent",
    # Genuine third-party npm packages (Hermes parser/ESTree), not our product.
    "hermes-parser",
    "hermes-estree",
)

# Exact-case protections. These are not prose: the Microsoft Store package identity
# is literally `NousResearchInc.HermesAgent`, and rewriting it would break signing.
# They are kept separate because STATIC_PROTECT is case-insensitive, and a
# case-insensitive `hermesagent` swallowed real product strings (an Azure signing
# profile name, contributor handles) on the first pass.
STATIC_PROTECT_CASED = (
    # The Microsoft Store package identity is a signing contract with a literal
    # product name; rewriting it breaks MSIX updates. Nothing else keeps the old
    # spelling: `HermesAgent/1.0` User-Agent strings become RaphaelAgent/1.0.
    "NousResearchInc.HermesAgent",
)

# Attribution data: GitHub handles, emails and the commits they own. Rewriting a
# handle silently un-credits the person, so these files are never rewritten.
SKIP_CONTENT_FILES = {
    "scripts/releases/authors_legacy.py",
    "scripts/releases/authors.py",
    "scripts/audit_pr_attribution.py",
    "scripts/add_contributor.py",
    "tests/scripts/test_contributor_map.py",
    # A signing artifact: the package identity is a contract with the Store, and a
    # comment there is not worth risking an update path.
    "apps/desktop/assets/msix-manifest.xml",
}

# Contributor attribution is history, not branding: real names, handles and email
# addresses must stay exactly as the people who earned them wrote them.
# Both sides of the address: `hermesagent26@gmail.com` and `kavi@local.hermes` are
# equally real identities, and a rewritten address silently stops matching its commits.
PROTECT_EMAIL_RE = re.compile(
    r"[A-Za-z0-9._%+-]*hermes[A-Za-z0-9._%+-]*@[A-Za-z0-9.-]+"
    r"|[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]*hermes[A-Za-z0-9.-]*",
    re.IGNORECASE,
)

# Subtrees excluded from content rewrites entirely: community catalog data and
# third-party repo pins whose text belongs to their real owners.
SKIP_CONTENT_PREFIXES = (
    "plugin-catalog/",
    "scripts/ci/catalog_core_imports/",
    "contributors/",
    # Raphael's own layer is authored in the target vocabulary and never comes from
    # upstream, so it must not be rewritten. This matters for raphael/env.py, whose
    # whole job is to mirror RAPHAEL_* to the OLD prefix: a rename pass would turn it
    # back into a self-mirror and silently break every third-party plugin.
    "raphael/",
    "native/",
)
# Same, for path renames (catalog ids are upstream data).
SKIP_RENAME_PREFIXES = (
    "plugin-catalog/",
    "scripts/ci/catalog_core_imports/",
    "contributors/",
)
# The legacy-name package: keys stay, values are current names.
COMPAT_DIR = "hermes_agent/compat/"
COMPAT_VALUE_ONLY = {"moves.py"}
COMPAT_SKIP = {"required_names.py"}

# Directory / file renames, longest token first so hermes_cli wins over hermes.
TOKEN_RENAMES = (
    ("hermes_tools_mcp_server", "raphael_tools_mcp_server"),
    ("hermes_cli", "raphael_cli"),
    ("hermes_bootstrap", "raphael_bootstrap"),
    ("hermes_constants_scratch", "raphael_constants_scratch"),
    ("hermes_constants", "raphael_constants"),
    ("hermes_logging", "raphael_logging"),
    ("hermes_startup_watchdog", "raphael_startup_watchdog"),
    ("hermes_state_common", "raphael_state_common"),
    ("hermes_state_compression", "raphael_state_compression"),
    ("hermes_state_coverage", "raphael_state_coverage"),
    ("hermes_state_dbfile", "raphael_state_dbfile"),
    ("hermes_state_errors", "raphael_state_errors"),
    ("hermes_state_fts", "raphael_state_fts"),
    ("hermes_state_gateway", "raphael_state_gateway"),
    ("hermes_state_guard", "raphael_state_guard"),
    ("hermes_state_health", "raphael_state_health"),
    ("hermes_state_holders", "raphael_state_holders"),
    ("hermes_state_identity", "raphael_state_identity"),
    ("hermes_state_ids", "raphael_state_ids"),
    ("hermes_state_lockguard", "raphael_state_lockguard"),
    ("hermes_state", "raphael_state"),
    ("hermes_yaml", "raphael_yaml"),
    ("hermes_paths", "raphael_paths"),
    ("hermes_home", "raphael_home"),
    ("hermes_agent", "raphael_agent"),
)

PROSE = (
    ("HERMES", "RAPHAEL"),
    ("Hermes Agent", "Raphael"),
    ("Hermes Web UI", "Raphael Web UI"),
    ("Hermes", "Raphael"),
    ("hermes", "raphael"),
)

# One pattern for every repository URL: the owner/repo part is protected, the
# path after it is renamed like any other prose.
_GITHUB_RE = re.compile(r"github\.com[:/][A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", re.IGNORECASE)
_STATIC_RES = tuple(
    re.compile(re.escape(token), re.IGNORECASE) for token in STATIC_PROTECT
)


def _looks_textual(path: Path) -> bool:
    """Cheap text test for the files an extension list would miss (extensionless
    launchers, ``cont-init.d`` hooks, ``s6-rc.d`` run scripts). A NUL byte in the
    first block means binary; everything else is decoded strictly later, so a
    mislabeled file is skipped there instead of being corrupted here."""
    try:
        with path.open("rb") as fh:
            return b"\x00" not in fh.read(8192)
    except OSError:
        return False


def iter_files(root: Path):
    for base, dirs, files in os.walk(root):
        rel_base = Path(base).relative_to(root)
        at_top = rel_base == Path(".")
        dirs[:] = [
            d for d in dirs
            if d not in ANYWHERE_SKIP_DIRS and not (at_top and d in TOP_SKIP_DIRS)
        ]
        for f in files:
            if f in SKIP_FILES:
                continue
            p = Path(base) / f
            if p.is_symlink():
                continue
            if (p.suffix.lower() in TEXT_EXT or f in TEXT_NAMES or f in {"hermes", "raphael"}
                    or _looks_textual(p)):
                yield p


class Renamer:
    def transform(self, text: str) -> str:
        saved: dict[str, str] = {}

        def save(value: str) -> str:
            key = f"\x00{len(saved)}\x00"
            saved[key] = value
            return key

        def keep(m: re.Match[str]) -> str:
            return save(m.group(0))

        # Static protections run first: `api.github.com/repos/<owner>/<repo>` would
        # otherwise be split by _GITHUB_RE at "github.com/repos/<owner>", leaving the
        # bare repo slug exposed to the prose pass.
        for pattern in _STATIC_RES:
            text = pattern.sub(keep, text)
        for token in STATIC_PROTECT_CASED:
            text = text.replace(token, save(token))
        text = _GITHUB_RE.sub(keep, text)
        text = PROTECT_EMAIL_RE.sub(keep, text)
        for old, new in TOKEN_RENAMES:
            text = text.replace(old, new)
        text = text.replace("HERMES_", "RAPHAEL_")
        text = re.sub(r"(?<![\w.])\.hermes(?![\w])", ".raphael", text)
        for old, new in PROSE:
            text = text.replace(old, new)
        for key, original in saved.items():
            text = text.replace(key, original)
        return text


def _new_name(name: str) -> str:
    def repl(m: re.Match[str]) -> str:
        got = m.group(0)
        if got == "Hermes":
            return "Raphael"
        if got == "HERMES":
            return "RAPHAEL"
        return "raphael"

    return re.sub(r"(?i)hermes", repl, name)


def rename_paths(root: Path, dry: bool) -> list[tuple[str, str]]:
    paths = [
        p.relative_to(root) for p in root.rglob("*")
        if not any(part in ANYWHERE_SKIP_DIRS for part in p.relative_to(root).parts)
        and not (p.relative_to(root).parts and p.relative_to(root).parts[0] in TOP_SKIP_DIRS)
    ]
    moves: list[tuple[Path, Path]] = []
    for rel in sorted(paths, key=lambda q: len(q.parts)):
        rel_s = rel.as_posix() + ("/" if (root / rel).is_dir() else "")
        if any(rel_s.startswith(prefix) for prefix in SKIP_RENAME_PREFIXES):
            continue
        if rel.name in SKIP_FILES:
            continue
        if "hermes" not in rel.name.lower():
            continue
        new = _new_name(rel.name)
        # The bare `hermes` launcher becomes a python module name so that the
        # `raphael/` persona package can take the plain name.
        if rel_s == "hermes":
            new = "raphael_launcher.py"
        moves.append((rel, rel.with_name(new)))

    resolved: list[tuple[str, str]] = []
    moved_dirs: set[Path] = set()
    for src, dst in moves:
        if any(parent in moved_dirs for parent in src.parents):
            continue
        resolved.append((str(src), str(dst)))
        if (root / src).is_dir():
            moved_dirs.add(src)
    if not dry:
        for src, dst in resolved:
            if (root / dst).exists():
                continue
            subprocess.run(["git", "mv", src, dst], cwd=root, check=False,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return resolved


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--root", default=".")
    args = ap.parse_args()
    root = Path(args.root).resolve()

    renamer = Renamer()

    changed: list[str] = []
    seen = 0
    for p in iter_files(root):
        rel = p.relative_to(root).as_posix()
        if rel in SKIP_CONTENT_FILES or any(rel.startswith(prefix) for prefix in SKIP_CONTENT_PREFIXES):
            continue
        seen += 1
        if seen % 2000 == 0:
            print(f"  scanned {seen} files ({len(changed)} changed)", file=sys.stderr)
        try:
            text = p.read_bytes().decode("utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if not re.search(r"(?i)hermes|RAPHAEL_", text):
            continue
        if rel.startswith(COMPAT_DIR):
            leaf = p.name
            if leaf in COMPAT_SKIP:
                continue
            if leaf in COMPAT_VALUE_ONLY:
                new = re.sub(
                    r'(:[ \t]*")([^"]+)(")',
                    lambda m: m.group(1) + renamer.transform(m.group(2)) + m.group(3),
                    text,
                )
            else:
                new = renamer.transform(text)
        else:
            new = renamer.transform(text)
        if new != text:
            changed.append(rel)
            if not args.check:
                # Bytes, not write_text: `.ps1` files are checked out CRLF (see .gitattributes)
                # and text-mode writes would rewrite every line as LF.
                p.write_bytes(new.encode("utf-8"))

    moves = rename_paths(root, dry=args.check)

    print(f"content files: {len(changed)}  path renames: {len(moves)}")
    for c in changed[:10]:
        print("  M", c)
    for src, dst in moves[:10]:
        print("  R", src, "->", dst)
    if args.check and (changed or moves):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
