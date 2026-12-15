"""Read and write a home's ``persona.py`` — the per-instance identity override.

Raphael's identity is code: ``raphael/persona.py`` loads ``$RAPHAEL_HOME/persona.py`` when it exists and
otherwise uses the packaged ``raphael/persona_packaged.py``. The dashboard persona editor and
``raphael profile create --soul`` need to read the effective identity text and write an override
without hand-formatting Python, so both go through here.

The file is parsed, never imported: writing a profile's persona must not execute it in the
dashboard process. Only ``RAPHAEL_IDENTITY`` is read as text; the other two names are preserved
verbatim when the file is rewritten.
"""

from __future__ import annotations

import ast
from pathlib import Path

PERSONA_FILE = "persona.py"

#: A pre-fork identity file. Never read at prompt time; adopted once, then archived.
LEGACY_SOUL_FILE = "SOUL.md"
LEGACY_SOUL_ARCHIVE = "SOUL.md.migrated"

_NAMES = ("RAPHAEL_IDENTITY", "RAPHAEL_OPERATING_FACTS", "RAPHAEL_BODY_GUIDANCE")


def persona_path(home: str | Path) -> Path:
    return Path(home) / PERSONA_FILE


def _literal_assignments(source: str) -> dict[str, str]:
    """``{name: str}`` for the three persona names when assigned a plain string literal.

    A computed expression is not guessed at: it is left out, and the caller falls back to the
    packaged text rather than showing a repr of Python code in the editor.
    """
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


def packaged_identity() -> str:
    from raphael.persona_packaged import RAPHAEL_IDENTITY

    return RAPHAEL_IDENTITY


def read_identity(home: str | Path) -> tuple[str, bool]:
    """``(effective_identity_text, has_override)`` for *home*.

    A home without a persona.py gets the packaged identity, which is exactly what the agent
    would run with.
    """
    path = persona_path(home)
    try:
        source = path.read_text(encoding="utf-8-sig")
    except OSError:
        return packaged_identity(), False
    identity = _literal_assignments(source).get("RAPHAEL_IDENTITY")
    return (identity if identity is not None else packaged_identity()), True


def render_persona(identity: str, facts: str = "", guidance: str = "") -> str:
    """A complete persona.py for *identity*, with the optional blocks as literals."""
    return (
        '"""Per-instance identity for this Raphael home (written by the persona editor)."""\n\n'
        f"RAPHAEL_IDENTITY = {identity!r}\n\n"
        f"RAPHAEL_OPERATING_FACTS = {facts!r}\n\n"
        f"RAPHAEL_BODY_GUIDANCE = {guidance!r}\n"
    )


def write_identity(home: str | Path, identity: str) -> Path:
    """Write *identity* as this home's persona.py, preserving the other two blocks.

    Atomic: a truncated persona.py would make the next start fall back to the packaged text
    with no way for the editor to know its document was lost.
    """
    from utils import atomic_write_text

    path = persona_path(home)
    existing = _literal_assignments(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write_text(
        path,
        render_persona(
            identity,
            facts=existing.get("RAPHAEL_OPERATING_FACTS", ""),
            guidance=existing.get("RAPHAEL_BODY_GUIDANCE", ""),
        ),
        preserve_mode=True,
        create_mode=0o644,
    )
    return path


def clear_identity(home: str | Path) -> bool:
    """Delete the override so the packaged persona applies again. False when there was none."""
    path = persona_path(home)
    try:
        path.unlink()
        return True
    except FileNotFoundError:
        return False


def _strip_frozen_bot_mode(text: str) -> str:
    """Drop the plugin-era "## Messaging other agents" block from adopted identity text.

    Older desktop builds appended a frozen roster to SOUL.md. The live section is injected per
    session by ``tools.bot_mode_probe``, so carrying the copy into persona.py would freeze a
    stale roster into every prompt and shadow the live one in Bot Chat (the same reason the
    40 → 41 config migration strips it). Degrade to the text as-is if the helper is missing.
    """
    try:
        from tools.bot_mode_probe import strip_legacy_protocol

        return strip_legacy_protocol(text).strip()
    except Exception:  # pragma: no cover — adoption must never fail on a helper import
        return text


def adopt_legacy_soul(home: str | Path) -> Path | None:
    """Turn a pre-fork ``SOUL.md`` into this home's ``persona.py``, once.

    Raphael's identity used to be SOUL.md. An upgraded home (or a profile shipped by an
    importer that still writes one) must not lose its identity just because the file is no
    longer read: the text becomes ``RAPHAEL_IDENTITY`` and the original is renamed to
    ``SOUL.md.migrated`` rather than deleted. Returns the written persona path, or None
    when there was nothing to adopt (no SOUL.md, empty, unreadable, or persona.py already
    set — an explicit override always wins).
    """
    home_path = Path(home)
    if (home_path / PERSONA_FILE).exists():
        return None
    legacy = home_path / LEGACY_SOUL_FILE
    if not legacy.is_file():
        return None
    try:
        text = legacy.read_text(encoding="utf-8-sig").strip()
    except OSError:
        return None
    if not text:
        return None
    written = write_identity(home_path, _strip_frozen_bot_mode(text))
    if not legacy.is_symlink():
        try:
            legacy.replace(home_path / LEGACY_SOUL_ARCHIVE)
        except OSError:
            pass  # the identity is saved; a read-only home keeps the original too
    # A symlinked SOUL.md is the user's own arrangement (often shared across profiles): the
    # identity is adopted, the link is left exactly where it is.
    return written
