"""Persona loader — the canonical identity can live OUTSIDE this repo.

``$RAPHAEL_HOME/persona.py`` (default ``~/.raphael/persona.py``) is the user-local
persona: repo updates, rebases and reinstalls can never clobber it. When that
file exists it is used; otherwise the packaged copy in ``raphael/persona_packaged.py``
applies, so bare homes and tests still get a persona (empty home = code persona).

Two access paths, on purpose:

* The module constants (``RAPHAEL_IDENTITY``, ``RAPHAEL_OPERATING_FACTS``,
  ``RAPHAEL_BODY_GUIDANCE``) are the packaged text, resolved once at import. They are
  what third-party code imports and what an old updater still finds.
* :func:`load_identity` re-reads the ACTIVE home's override when its mtime/size
  changes. Prompt building uses this, so editing persona.py and running
  ``raphael sessions refresh-prompts`` (or starting the next turn on a rebuilt agent)
  adopts the new identity without a process restart — the same behavior the old
  SOUL.md slot had.

Only the three assignments are read, as literals: importing a profile's persona
inside the gateway would execute arbitrary code from a directory a profile
distribution can write.
"""

from __future__ import annotations

import ast
import os
from pathlib import Path
from typing import Optional

from raphael.persona_packaged import (
    RAPHAEL_BODY_GUIDANCE,
    RAPHAEL_IDENTITY,
    RAPHAEL_OPERATING_FACTS,
)

_NAMES = ("RAPHAEL_IDENTITY", "RAPHAEL_OPERATING_FACTS", "RAPHAEL_BODY_GUIDANCE")

# (path, mtime_ns, size) -> parsed values. A hit is one stat() call.
_cache: dict[tuple[str, int, int], tuple[str, str, str]] = {}


def _active_home(home: str | Path | None) -> Optional[Path]:
    if home is not None:
        return Path(home)
    try:
        from raphael_constants import get_raphael_home

        return Path(get_raphael_home())
    except Exception:
        explicit = os.environ.get("RAPHAEL_HOME")
        return Path(explicit) if explicit else None


def _literal_assignments(source: str) -> dict[str, str]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return {}
    found: dict[str, str] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in _NAMES:
                value = node.value
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    found[target.id] = value.value
    return found


def load_identity(home: str | Path | None = None, *,
                  default: str | None = None) -> tuple[str, str, str]:
    """``(identity, operating_facts, body_guidance)`` for *home* (default: the active home).

    A missing, unreadable or invalid ``persona.py`` falls back to the packaged text name by
    name, so a half-written override cannot blank the identity. *default* overrides the
    packaged identity text: the prompt builder passes its own module constant so a test (or a
    caller that rewrote that seam) keeps working.
    """
    packaged = (default if default is not None else RAPHAEL_IDENTITY,
                RAPHAEL_OPERATING_FACTS, RAPHAEL_BODY_GUIDANCE)
    base = _active_home(home)
    if base is None:
        return packaged
    path = base / "persona.py"
    try:
        stat = path.stat()
    except OSError:
        return packaged
    key = (str(path), stat.st_mtime_ns, stat.st_size)
    cached = _cache.get(key)
    if cached is not None:
        return cached
    try:
        source = path.read_text(encoding="utf-8-sig")
    except OSError:
        return packaged
    found = _literal_assignments(source)
    if not found:
        return packaged
    values = (
        found.get("RAPHAEL_IDENTITY", packaged[0]),
        found.get("RAPHAEL_OPERATING_FACTS", packaged[1]),
        found.get("RAPHAEL_BODY_GUIDANCE", packaged[2]),
    )
    # One entry per file: a long-lived gateway must not grow with every save.
    for stale in [k for k in _cache if k[0] == key[0]]:
        _cache.pop(stale, None)
    _cache[key] = values
    return values
