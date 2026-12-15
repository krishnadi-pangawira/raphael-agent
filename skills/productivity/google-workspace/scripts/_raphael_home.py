"""Resolve RAPHAEL_HOME for standalone skill scripts.

Skill scripts may run outside the Raphael process (e.g. system Python,
nix env, CI) where ``raphael_constants`` is not importable.  This module
provides the same ``get_raphael_home()`` and ``display_raphael_home()``
contracts as ``raphael_constants`` without requiring it on ``sys.path``.

When ``raphael_constants`` IS available it is used directly so that any
future enhancements (profile resolution, Docker detection, etc.) are
picked up automatically.  The fallback path replicates the core logic
from ``raphael_constants.py`` using only the stdlib.

All scripts under ``google-workspace/scripts/`` should import from here
instead of duplicating the ``RAPHAEL_HOME = Path(os.getenv(...))`` pattern.
"""

from __future__ import annotations

import os
from pathlib import Path

try:
    from raphael_constants import display_raphael_home
    from raphael_constants import get_raphael_home
except (ModuleNotFoundError, ImportError):

    def get_raphael_home() -> Path:
        """Return the Raphael home directory (default: ~/.raphael).

        Mirrors ``raphael_constants.get_raphael_home()``."""
        val = os.environ.get("RAPHAEL_HOME", "").strip()
        return Path(val) if val else Path.home() / ".raphael"

    def display_raphael_home() -> str:
        """Return a user-friendly ``~/``-shortened display string.

        Mirrors ``raphael_constants.display_raphael_home()``."""
        home = get_raphael_home()
        try:
            return "~/" + home.relative_to(Path.home()).as_posix()
        except ValueError:
            return str(home)
