"""Resolve RAPHAEL_HOME for standalone skill scripts.

Skill scripts may run outside the Raphael process (system Python, nix env,
CI) where ``raphael_constants`` is not importable.  This module provides the
same ``get_raphael_home()`` contract without requiring it on ``sys.path``.

When ``raphael_constants`` IS available it is used directly so profile
resolution and any future enhancements are picked up automatically.
"""

from __future__ import annotations

import os
from pathlib import Path

try:
    from raphael_constants import get_raphael_home
except (ModuleNotFoundError, ImportError):

    def get_raphael_home() -> Path:
        """Return the Raphael home directory (default: ``~/.raphael``)."""
        val = os.environ.get("RAPHAEL_HOME", "").strip()
        return Path(val) if val else Path.home() / ".raphael"
