"""Home initialization must survive a SOUL.md symlink it never touches.

Upstream seeded ``SOUL.md`` on first run, and a cyclic (``SOUL.md -> SOUL.md``,
ELOOP) or dangling link made that seed raise ``OSError``, which
``initialize_home`` turned into ``HomeInitializationError`` on every gateway spawn
(launchd exit-75 relaunch storm). Raphael seeds nothing, so the failure mode is gone
by construction — but ``initialize_home`` still walks a user's home, and a
leftover link from a pre-fork install must not break it either.
"""

import pytest

from raphael_cli.config_home import initialize_home

_SUBDIRS = ("cron", "sessions", "logs", "memories")


@pytest.mark.parametrize("target", ["SOUL.md", "missing-dir/SOUL.md"], ids=["cyclic", "dangling"])
def test_initialize_home_survives_an_unwritable_soul_symlink(tmp_path, target):
    home = tmp_path / ".raphael"
    home.mkdir()
    soul = home / "SOUL.md"
    soul.symlink_to(home / target)

    initialize_home(home, _SUBDIRS, set())

    # No seed, no replace: the link is left exactly as the user made it.
    assert soul.is_symlink()
    assert not [p for p in home.iterdir() if p.name.startswith(".SOUL.md.")]


def test_no_soul_md_is_created_by_initialization(tmp_path):
    home = tmp_path / ".raphael"
    home.mkdir()

    initialize_home(home, _SUBDIRS, set())

    assert not (home / "SOUL.md").exists()


def test_soul_symlink_to_customized_file_is_left_alone(tmp_path):
    """Control: a resolving link survives and its content is untouched. Its text is adopted
    into persona.py (the identity the prompt actually reads), but the link itself — often
    shared across profiles — is never renamed or rewritten."""
    from raphael.persona import load_identity

    home = tmp_path / ".raphael"
    home.mkdir()
    target = tmp_path / "shared-identity.md"
    target.write_text("custom identity\n", encoding="utf-8")
    soul = home / "SOUL.md"
    soul.symlink_to(target)

    initialize_home(home, _SUBDIRS, set())

    assert soul.is_symlink()
    assert target.read_text(encoding="utf-8") == "custom identity\n"
    assert load_identity(home)[0] == "custom identity"
