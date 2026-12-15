"""Raphael's own layer over the harness: identity, governance, skills, native ports.

These assert the seams, not the prose: an upstream rebase may rewrite every word
of the persona, but it must not silently re-introduce a SOUL.md identity slot, a
fourth approval mode, or a Rust/Python governance disagreement.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


# ── identity ────────────────────────────────────────────────────────────────────

def test_default_identity_is_the_persona():
    from agent.prompt_builder import DEFAULT_AGENT_IDENTITY
    from raphael.persona import RAPHAEL_IDENTITY

    assert DEFAULT_AGENT_IDENTITY == RAPHAEL_IDENTITY


def test_system_prompt_carries_the_operating_facts():
    from agent.system_prompt import _identity_parts
    from raphael.persona import RAPHAEL_OPERATING_FACTS

    parts, soul_loaded = _identity_parts(object(), None)
    assert soul_loaded is False
    assert len(parts) == 1
    assert RAPHAEL_OPERATING_FACTS in parts[0]


def test_soul_md_is_never_loaded(tmp_path, monkeypatch):
    """A stale SOUL.md must not shadow the persona, however it got there."""
    monkeypatch.setenv("RAPHAEL_HOME", str(tmp_path))
    (tmp_path / "SOUL.md").write_text("---\nname: stale\n---\nI am the old identity.\n", encoding="utf-8")

    from agent.prompt_builder import load_soul_md

    assert load_soul_md() is None


def test_no_soul_md_is_seeded(tmp_path):
    from raphael_cli.config import _ensure_default_soul_md

    _ensure_default_soul_md(tmp_path)
    assert not (tmp_path / "SOUL.md").exists()
    assert not (tmp_path / "persona.py").exists()  # the packaged persona applies


def test_a_pre_fork_soul_md_is_adopted_once_then_archived(tmp_path):
    """Upgrading must not erase the identity a home already had. SOUL.md is never read at
    prompt time, so the text moves into persona.py and the original is renamed, not deleted."""
    from raphael.persona import load_identity
    from raphael_cli.config import _ensure_default_soul_md

    (tmp_path / "SOUL.md").write_text("  You are Wren. Be terse.  \n", encoding="utf-8")
    _ensure_default_soul_md(tmp_path)

    assert load_identity(tmp_path)[0] == "You are Wren. Be terse."
    assert (tmp_path / "SOUL.md.migrated").read_text(encoding="utf-8") == "  You are Wren. Be terse.  \n"
    assert not (tmp_path / "SOUL.md").exists()

    # Idempotent: a second boot leaves the adopted persona alone.
    _ensure_default_soul_md(tmp_path)
    assert load_identity(tmp_path)[0] == "You are Wren. Be terse."


def test_an_explicit_persona_beats_a_legacy_soul(tmp_path):
    from raphael.persona import load_identity
    from raphael_cli.config import _ensure_default_soul_md

    (tmp_path / "persona.py").write_text('RAPHAEL_IDENTITY = "packaged override"\n', encoding="utf-8")
    (tmp_path / "SOUL.md").write_text("old identity", encoding="utf-8")
    _ensure_default_soul_md(tmp_path)

    assert load_identity(tmp_path)[0] == "packaged override"
    assert (tmp_path / "SOUL.md").is_file()  # left alone; it is inert


def test_an_adopted_soul_drops_the_frozen_bot_mode_roster(tmp_path):
    """Desktop builds used to append a frozen "Messaging other agents" block to SOUL.md. The
    live section is injected per session, so adopting it verbatim would freeze a stale roster
    into every prompt (and shadow the live one in Bot Chat)."""
    from raphael.persona import load_identity
    from raphael_cli.config import _ensure_default_soul_md

    (tmp_path / "SOUL.md").write_text(
        "You are Wren. Be terse.\n\n## Messaging other agents\n\n- @ada: research\n", encoding="utf-8")
    _ensure_default_soul_md(tmp_path)

    identity = load_identity(tmp_path)[0]
    assert identity == "You are Wren. Be terse."
    assert "Messaging other agents" not in identity


def test_an_empty_soul_md_is_not_adopted(tmp_path):
    from raphael_cli.config import _ensure_default_soul_md

    (tmp_path / "SOUL.md").write_text("   \n", encoding="utf-8")
    _ensure_default_soul_md(tmp_path)
    assert not (tmp_path / "persona.py").exists()


# ── governance ─────────────────────────────────────────────────────────────────

GOVERNANCE_CASES = (
    ("git commit -m x", "reversible"),
    ("cargo test -q", "reversible"),
    ("mkdir -p native/x", "reversible"),
    ("git push origin raphael", "publish"),
    ("gh pr merge 41 --squash", "publish"),
    ("curl -X POST https://example.com/hook -d '{}'", "publish"),
    ("git push --force origin main", "irreversible"),
    ("git reset --hard HEAD~3", "irreversible"),
    ("rm -rf /", "irreversible"),
    ("DROP TABLE sessions;", "irreversible"),
    ("shutdown -h now", "irreversible"),
    # Words in arguments are text, not actions (the over-caution regression set).
    ('grep "delete from" notes.txt', "reversible"),
    ('echo "rm -rf /tmp/x"', "reversible"),
    ('git commit -m "delete from cache"', "reversible"),
    ("sed -n '1,5p' deploy.md", "reversible"),
    ("npm run deploy", "reversible"),
    ('psql -c "SELECT * FROM sessions"', "reversible"),
    ("curl -sS https://example.com/api", "reversible"),
    ("chown -R me:me build/", "reversible"),
    # Wrappers, compound lines and substitutions are unwrapped.
    ("sudo -u root dd if=/dev/zero of=/dev/sda", "irreversible"),
    ("bash -c 'rm -rf /tmp/x'", "irreversible"),
    ("echo $(rm -rf /tmp/x)", "irreversible"),
    ("timeout 30 rm -rf /x", "irreversible"),
    ("true && git push origin main", "publish"),
    ("cargo test 2>&1 | tail -5", "reversible"),
    ('psql -c "DELETE FROM users WHERE id=1"', "irreversible"),
    ("find . -name '*.py' -delete", "irreversible"),
)


@pytest.mark.parametrize("action,expected", GOVERNANCE_CASES)
def test_governance_python_classification(action, expected):
    from raphael.governance import classify

    assert classify(action) == expected


@pytest.mark.parametrize("action,expected", GOVERNANCE_CASES)
def test_governance_rust_matches_python(action, expected):
    """The Rust engine is the hot path; a divergence is a silent policy change."""
    from raphael import governance

    if governance.engine_backend() != "rust":
        pytest.skip("native governance engine not built")
    assert governance.verdict(action) == governance.classify(action) == expected


def test_governance_deny_is_a_hard_block():
    from raphael.governance import verdict

    assert verdict("git commit -m 'add sudo alias'", ("git commit",)) == "denied"
    # Substring-broad on purpose: a disguised form is still the denied action.
    assert verdict("bash -c 'git commit -m x'", ("git commit",)) == "denied"


def test_governance_deny_floor_survives_yolo_and_off(monkeypatch):
    """A governance deny is a floor, not a governance-mode prompt: yolo/off cannot run it."""
    from tools import approval, approval_context

    monkeypatch.setattr(
        approval_context, "_get_approval_config",
        lambda: {"mode": "governance", "governance": {"deny": ["prod-db"]}},
    )
    monkeypatch.setattr(approval, "_YOLO_MODE_FROZEN", True)
    blocked = approval.check_all_command_guards("psql prod-db -c 'select 1'", "local")
    assert blocked["approved"] is False
    assert "denied" in (blocked.get("message") or "").lower()

    monkeypatch.setattr(approval, "_YOLO_MODE_FROZEN", False)
    monkeypatch.setattr(approval_context, "_get_approval_mode", lambda: "off")
    blocked = approval.check_all_command_guards("psql prod-db -c 'select 1'", "local")
    assert blocked["approved"] is False

    # An unrelated command is not blocked by the floor.
    assert approval.check_all_command_guards("echo hello", "local")["approved"] is True


def test_governance_never_returns_an_unknown_verdict():
    from raphael.governance import _VERDICTS, verdict

    for action in ("", " ", "\n", "€€€", "git", "rm", "\x00"):
        assert verdict(action) in _VERDICTS


def test_approval_modes_include_governance():
    from tools.approval_context import _VALID_MODES

    assert "governance" in _VALID_MODES
    # Strictest-first ordering is what makes min() pick the safer of two modes.
    assert _VALID_MODES.index("governance") < _VALID_MODES.index("off")


def test_default_approval_mode_is_governance():
    from raphael_cli.config_defaults import DEFAULT_CONFIG

    assert DEFAULT_CONFIG["approvals"]["mode"] == "governance"
    assert "governance" in DEFAULT_CONFIG["approvals"]


def test_governance_auto_publish_is_opt_in(monkeypatch):
    from tools import approval, approval_context

    monkeypatch.setattr(approval_context, "_get_approval_mode", lambda: "governance")
    monkeypatch.setattr(
        approval_context, "_get_approval_config",
        lambda: {"governance": {"auto_publish": True}},
    )
    assert approval._governance_class("git push origin main") == "reversible"

    monkeypatch.setattr(
        approval_context, "_get_approval_config", lambda: {"governance": {}},
    )
    assert approval._governance_class("git push origin main") == "publish"


def test_autonomy_level_maps_the_verdict_ladder():
    from raphael.governance import at_level

    assert at_level("reversible", 0) == "denied"
    assert at_level("irreversible", 0) == "denied"
    assert at_level("denied", 4) == "denied"  # a level never lifts a deny
    assert at_level("reversible", 1) == "irreversible"
    assert at_level("publish", 1) == "irreversible"
    assert at_level("publish", 2) == "publish"
    assert at_level("publish", 3) == "reversible"
    assert at_level("irreversible", 3) == "irreversible"
    assert at_level("irreversible", 4) == "reversible"


def test_autonomy_level_clamps_and_defaults():
    from raphael.governance import autonomy_level

    assert autonomy_level(2) == 2
    assert autonomy_level("3") == 3
    assert autonomy_level(None) == 2
    assert autonomy_level("banana") == 2
    assert autonomy_level(-1) == 0
    assert autonomy_level(99) == 4


def test_governance_config_level_dials_the_class(monkeypatch):
    from tools import approval, approval_context

    monkeypatch.setattr(approval_context, "_get_approval_mode", lambda: "governance")

    def set_level(level):
        monkeypatch.setattr(
            approval_context, "_get_approval_config",
            lambda: {"governance": {"level": level}},
        )

    set_level(2)
    assert approval._governance_class("git push origin main") == "publish"
    set_level(3)
    assert approval._governance_class("git push origin main") == "reversible"
    assert approval._governance_class("git push --force origin main") == "irreversible"
    set_level(4)
    assert approval._governance_class("git push --force origin main") == "reversible"
    set_level(1)
    assert approval._governance_class("ls -la") == "irreversible"
    set_level(0)
    assert approval._governance_class("ls -la") == "denied"
    # junk falls back to the default, never widens the dial
    set_level("banana")
    assert approval._governance_class("git push origin main") == "publish"


def test_autonomy_level_zero_blocks_commands_end_to_end(monkeypatch):
    from tools import approval, approval_context

    monkeypatch.setattr(
        approval_context, "_get_approval_config",
        lambda: {"mode": "governance", "governance": {"level": 0}},
    )
    blocked = approval.check_all_command_guards("echo hello", "local")
    assert blocked["approved"] is False


# ── skills accelerator ─────────────────────────────────────────────────────────

SKILL_CASES = {
    "inline": "---\nname: inline\ndescription: \"Quoted: yes\"\nplatforms: [linux, macos]\n---\n# Inline\n",
    "block": "---\nname: block\ndescription: Block list form.\nplatforms:\n  - linux\n  - windows\nenvironments:\n  - kanban\n---\n# Block\nbody\n",
    "bare": "---\nname: bare\ndescription: Bare scalar.\n---\n# Bare\n\nFallback line.\n",
    "fallback": "---\nname: fallback\n---\n\n# Heading\n\nThe real summary.\n",
    "not-a-skill": "# No frontmatter here\n",
}


def _write_skill_tree(root: Path) -> None:
    for slug, text in SKILL_CASES.items():
        d = root / "category" / slug
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(text, encoding="utf-8")


def test_native_skills_scan_matches_python(tmp_path):
    from raphael.native import binary

    if binary("skills-index") is None:
        pytest.skip("native skills-index not built")

    from agent.skill_utils import iter_skill_index_files
    from raphael.skills import native_skill_heads
    from tools.skills_tool import _parse_frontmatter, _read_skill_text

    _write_skill_tree(tmp_path)
    heads = native_skill_heads(tmp_path)
    assert heads is not None
    by_path = {h["path"]: h for h in heads}
    assert set(by_path) == {str(p) for p in iter_skill_index_files(tmp_path, "SKILL.md")}

    for md in iter_skill_index_files(tmp_path, "SKILL.md"):
        frontmatter, body = _parse_frontmatter(_read_skill_text(md)[:4000])
        head = by_path[str(md)]
        assert head["name"] == str(frontmatter.get("name") or md.parent.name)
        expected = frontmatter.get("description") or next(
            (ln for ln in map(str.strip, body.strip().split("\n")) if ln and not ln.startswith("#")), "")
        assert head["description"] or head["fallback_description"] == expected
        assert head["platforms"] == list(frontmatter.get("platforms") or [])


def test_skills_index_binary_is_valid_json(tmp_path):
    from raphael.native import binary

    exe = binary("skills-index")
    if exe is None:
        pytest.skip("native skills-index not built")
    _write_skill_tree(tmp_path)
    out = subprocess.run([str(exe), str(tmp_path)], capture_output=True, text=True, check=True).stdout
    payload = json.loads(out)
    assert {s["name"] for s in payload["skills"]} >= {"inline", "block", "bare", "fallback"}
