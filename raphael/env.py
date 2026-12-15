"""Keep the pre-rename environment namespace working.

Raphael's own readers all use ``RAPHAEL_*``. Third-party plugins, MCP definitions, cron
jobs and skills written against the upstream harness still read ``HERMES_*``, and
a rebase renames every in-tree reader but not the code living in someone's
``~/.raphael/plugins``. Rather than teach every plugin a new prefix (and break it on
the next update), anything the shell sets as ``RAPHAEL_FOO`` is mirrored to
``HERMES_FOO`` when that is unset.

Idempotent, and it never overwrites a value the caller set explicitly, so a user
who deliberately sets both keeps their own choice.
"""

from __future__ import annotations

import os

LEGACY_PREFIX = "HERMES_"
PREFIX = "RAPHAEL_"


def mirror_env(prefix: str = PREFIX, target: str = LEGACY_PREFIX) -> list[str]:
    """Copy ``<prefix><NAME>`` to ``<target><NAME>`` for every name not already set.

    Returns the names it mirrored, for ``raphael doctor`` and tests.
    """
    mirrored: list[str] = []
    for key, value in list(os.environ.items()):
        if not key.startswith(prefix):
            continue
        legacy = target + key[len(prefix):]
        if not os.environ.get(legacy):
            os.environ[legacy] = value
            mirrored.append(legacy)
    return mirrored
