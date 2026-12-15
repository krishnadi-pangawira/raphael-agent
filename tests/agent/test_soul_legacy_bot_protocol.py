"""The plugin-era "## Messaging other agents" SOUL append is dead weight, and Raphael
never loads SOUL.md at all: the server injects the live section in Bot Chat only.
A SOUL.md left on disk from a pre-fork home still gets its stale protocol section
stripped by the migration, and Bot Chat still injects the live one."""

from tools import bot_mode_probe

LEGACY = "# Me\n\nBe terse.\n\n## Messaging other agents\n\nold plugin text\n- `bot-a`\n"


def test_load_soul_md_returns_none_even_with_a_real_file(tmp_path, monkeypatch):
    from agent import prompt_builder

    home = tmp_path / ".raphael"
    home.mkdir()
    monkeypatch.setenv("RAPHAEL_HOME", str(home))
    (home / "SOUL.md").write_text(LEGACY + "\n## Symbols\n\nuse ◆\n", encoding="utf-8")

    assert prompt_builder.load_soul_md(home_override=home) is None

    # Bot Chat itself keeps the live section: nothing suppresses the probe.
    bot_mode_probe._reset_cache_for_tests()
    (home / "profiles" / "bot").mkdir(parents=True)
    (home / "profiles" / "bot" / "profile.yaml").write_text("ui_meta:\n  raphael-bots: {}\n", encoding="utf-8")
    assert "`@bot`" in bot_mode_probe.get_bot_mode_protocol_section(home)


def test_migration_41_strips_every_profile_soul_once(tmp_path, monkeypatch):
    from raphael_cli.config_migrations import _migrate_to_41

    home = tmp_path / ".raphael"
    (home / "profiles" / "worker").mkdir(parents=True)
    monkeypatch.setenv("RAPHAEL_HOME", str(home))
    (home / "SOUL.md").write_text(LEGACY, encoding="utf-8")
    (home / "profiles" / "worker" / "SOUL.md").write_text("# Worker\n\n## Messaging other agents\nx\n", encoding="utf-8")

    results = {"config_added": []}
    _migrate_to_41(results, quiet=True)

    assert (home / "SOUL.md").read_text(encoding="utf-8") == "# Me\n\nBe terse.\n"
    assert (home / "profiles" / "worker" / "SOUL.md").read_text(encoding="utf-8") == "# Worker\n"
    assert results["config_added"] and "default" in results["config_added"][0] and "worker" in results["config_added"][0]
    _migrate_to_41(results := {"config_added": []}, quiet=True)
    assert results["config_added"] == []  # idempotent: nothing left to strip
