"""Raphael has no SOUL.md identity slot.

Upstream seeds ``~/.raphael/SOUL.md`` on first run and treats it as identity slot #1.
Raphael's identity is code (``raphael/persona.py``, or ``$RAPHAEL_HOME/persona.py`` for a
user-local override), so a SOUL.md that exists for any reason — a pre-fork home, a
distribution profile, a plugin — must never reach the system prompt. These tests
pin that contract so a rebase cannot quietly restore the old slot.
"""

import threading


def test_soul_md_is_never_loaded_from_a_profile_home(tmp_path, monkeypatch):
    from agent import prompt_builder

    default_home = tmp_path / "default"
    default_home.mkdir()
    (default_home / "SOUL.md").write_text(
        "DEFAULT SOUL — must never reach a prompt", encoding="utf-8"
    )

    bot_home = tmp_path / "profiles" / "mybot"
    bot_home.mkdir(parents=True)
    (bot_home / "SOUL.md").write_text("BOT SOUL", encoding="utf-8")

    monkeypatch.setenv("RAPHAEL_HOME", str(default_home))

    result = {}

    def build():
        result["soul"] = prompt_builder.load_soul_md(home_override=bot_home)

    t = threading.Thread(target=build)
    t.start()
    t.join()

    assert result["soul"] is None


def test_soul_md_is_never_loaded_from_the_ambient_home(tmp_path, monkeypatch):
    from agent import prompt_builder

    home = tmp_path / "home"
    home.mkdir()
    (home / "SOUL.md").write_text("AMBIENT SOUL", encoding="utf-8")
    monkeypatch.setenv("RAPHAEL_HOME", str(home))

    assert prompt_builder.load_soul_md() is None


def test_context_files_never_reinject_a_soul(tmp_path, monkeypatch):
    """Even the context-file tier must skip SOUL.md, or it comes back in slot #2."""
    from agent import prompt_builder

    home = tmp_path / "home"
    home.mkdir()
    (home / "SOUL.md").write_text("STALE SOUL", encoding="utf-8")
    monkeypatch.setenv("RAPHAEL_HOME", str(home))

    rendered = prompt_builder.build_context_files_prompt(
        cwd=tmp_path, skip_soul=True, home_override=home
    )
    assert "STALE SOUL" not in (rendered or "")
