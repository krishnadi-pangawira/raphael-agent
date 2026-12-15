"""Locate and run Raphael's native accelerators.

Every accelerator is optional. When a binary or library has not been built the
caller falls back to the Python implementation, so a plain source checkout
behaves exactly as before and nothing here is on a path that can fail a turn.

Lookup order: ``$RAPHAEL_NATIVE_DIR``, ``~/.raphael/native``, then the repo's
``native/target/{release,debug}``. A missing tool is not an error — it is a
``None`` the caller already handles.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

_TIMEOUT = 30.0


def _raphael_home() -> Optional[Path]:
    """The active profile home, through the harness resolver.

    Never ``Path.home()/".raphael"``: that ignores a profile override and reads the
    user's real home from a test (tests/home_io_guard.py refuses it).
    """
    try:
        from raphael_constants import get_raphael_home

        return Path(get_raphael_home())
    except Exception:
        explicit = os.environ.get("RAPHAEL_HOME")
        return Path(explicit) if explicit else None


def _roots() -> list[Path]:
    roots: list[Path] = []
    if explicit := os.environ.get("RAPHAEL_NATIVE_DIR"):
        roots.append(Path(explicit))
    home = _raphael_home()
    if home is not None:
        roots.append(home / "native")
    repo = Path(__file__).resolve().parent.parent
    # Each crate is its own Cargo project (no shared workspace), so a build lands in
    # native/<crate>/target/<profile>. A shared native/target is checked too, for a
    # workspace build or an install that copies every binary into one folder.
    for profile in ("release", "debug"):
        roots.append(repo / "native" / "target" / profile)
        roots.extend(sorted((repo / "native").glob(f"*/target/{profile}")))
    return roots


def binary(name: str) -> Optional[Path]:
    """Path to a built accelerator, or None when it is not available."""
    exe = f"{name}.exe" if os.name == "nt" else name
    for root in _roots():
        candidate = root / exe
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return candidate
    found = shutil.which(name)
    return Path(found) if found else None


def run_json(name: str, *args: str, timeout: float = _TIMEOUT) -> Any:
    """Run *name* with *args* and parse its JSON stdout, or None on any failure."""
    exe = binary(name)
    if exe is None:
        return None
    try:
        proc = subprocess.run(
            [str(exe), *args], stdin=subprocess.DEVNULL, capture_output=True,
            timeout=timeout, check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        logger.debug("native %s failed to start: %s", name, exc)
        return None
    if proc.returncode != 0:
        logger.debug("native %s exited %s: %s", name, proc.returncode,
                     proc.stderr.decode("utf-8", "replace")[:200])
        return None
    try:
        return json.loads(proc.stdout.decode("utf-8", "replace") or "null")
    except ValueError:
        logger.debug("native %s produced non-JSON output", name)
        return None


_NATIVE_BINARIES = ("skills-index", "capability-index")


def available() -> dict[str, bool]:
    """Which accelerators are built, for ``raphael doctor`` and the status line."""
    return {name: binary(name) is not None for name in _NATIVE_BINARIES}
