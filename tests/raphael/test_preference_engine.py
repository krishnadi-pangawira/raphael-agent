"""Preference engine: explicit user preference (like / dislike / setpoint / reset) and persistence."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[2]
ENGINE_PATH = REPO / "preferences" / "engine.py"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture()
def pe(tmp_path):
    mod = _load("raphael_pref_engine_test", ENGINE_PATH)
    mod.STATE_PATH = str(tmp_path / "state.json")
    return mod


def test_like_moves_weight_toward_the_dim(pe):
    e = pe.PreferenceEngine()
    i = e.v["dims"].index("warmth")
    before = e.w[i]
    assert e.like("warmth", 2.0) is True
    assert e.w[i] > before
    assert abs(sum(e.w) - 1.0) < 1e-12
    assert all(0 < x < 1 for x in e.w)


def test_dislike_moves_weight_away(pe):
    e = pe.PreferenceEngine()
    i = e.v["dims"].index("safety")
    before = e.w[i]
    assert e.dislike("safety", 2.0) is True
    assert e.w[i] < before
    assert e.likes == {"safety": -2.0}


def test_unknown_dim_and_bad_amount_are_rejected(pe):
    e = pe.PreferenceEngine()
    before = list(e.w)
    assert e.like("charisma") is False
    assert e.like("warmth", float("nan")) is False
    assert e.like(99, 1.0) is False
    assert e.w == before


def test_setpoint_clamps(pe):
    e = pe.PreferenceEngine()
    i = e.v["dims"].index("autonomy")
    assert e.set_setpoint("autonomy", 1.7) is True
    assert e.s[i] == 1.0
    assert e.set_setpoint("autonomy", -0.2) is True
    assert e.s[i] == 0.0
    assert e.set_setpoint("nope", 0.5) is False


def test_likes_survive_save_and_load_and_td_update(pe):
    e = pe.PreferenceEngine()
    e.like("growth", 1.5)
    e.set_setpoint("warmth", 0.9)
    e.td_update("k", [0.1, 0.0, 0.0, 0.2, 0.0], 1.0)
    e.save()
    loaded = pe.PreferenceEngine.load()
    assert loaded.likes == {"growth": 1.5}
    assert loaded.s[e.v["dims"].index("warmth")] == 0.9
    assert loaded.logits == e.logits
    assert loaded.w == pytest.approx(e.w)


def test_reset_clears_everything(pe):
    e = pe.PreferenceEngine()
    e.like("connection", 2.0)
    e.set_setpoint("growth", 1.0)
    e.td_update("k", [1.0, 0.0, 0.0, 0.0, 0.0], 1.0)
    e.reset()
    assert e.likes == {} and e.t == 0 and e.V == {}
    assert e.s == [0.5] * len(e.v["dims"])
    assert e.logits == [0.0] * len(e.v["dims"])
    assert e.w == pytest.approx([1 / len(e.w)] * len(e.w))


def test_state_without_likes_still_loads(pe, tmp_path):
    (tmp_path / "state.json").write_text(json.dumps({
        "logits": [0.1, 0.0, 0.0, 0.0, 0.0],
        "h": [0.5] * 5, "s": [0.5] * 5, "V": {}, "t": 3,
    }), encoding="utf-8")
    e = pe.PreferenceEngine.load()
    assert e.likes == {}
    assert e.t == 3
    assert e.w[0] > e.w[1]


def _plugin(pe, monkeypatch):
    plugin = _load("raphael_prefs_plugin_auto_test", REPO / "plugins" / "preference-engine" / "__init__.py")
    monkeypatch.setattr(plugin, "_PREFS", REPO / "preferences")
    monkeypatch.setattr(plugin, "_last_candidate", None)
    monkeypatch.setattr(plugin, "_ctx", None)
    e = pe.PreferenceEngine()
    monkeypatch.setattr(plugin, "_eng", lambda: pe.SafeEngine(e))
    return plugin, e


class _FakeLlm:
    def __init__(self, parsed):
        self.parsed = parsed
        self.calls = []

    def complete_structured(self, **kw):
        self.calls.append(kw)
        return SimpleNamespace(parsed=self.parsed)


class _FakeCtx:
    def __init__(self, parsed):
        self.llm = _FakeLlm(parsed)


def test_semantic_profiler_applies_likes_setpoints_notes_and_reward(pe, monkeypatch, tmp_path):
    plugin, e = _plugin(pe, monkeypatch)
    plugin._last_candidate = {"key": "write", "delta_v": [0.0, 0.0, 0.4, 0.0, 0.0]}
    plugin._ctx = _FakeCtx({
        "reward": 0.8,
        "adjustments": [{"dim": "warmth", "direction": "like", "strength": 1.5}],
        "setpoints": [{"dim": "autonomy", "value": 0.9}],
        "notes": ["prefers concise answers"],
    })
    applied = plugin._analyse_turn("you explain too much; keep it short and warm please", "Here is a long answer")
    assert "like:warmth" in applied and "set:autonomy" in applied and "reward:+0.8" in applied
    assert e.likes == {"warmth": 1.5}
    assert e.s[e.v["dims"].index("autonomy")] == 0.9
    assert e.notes == ["prefers concise answers"]
    assert e.V["write"] > 0
    assert (tmp_path / "state.json").is_file()


def test_semantic_profiler_ignores_no_signal_and_bad_output(pe, monkeypatch):
    plugin, e = _plugin(pe, monkeypatch)
    plugin._ctx = _FakeCtx({"reward": 0, "adjustments": [], "setpoints": [], "notes": []})
    assert plugin._analyse_turn("what time is it", "12:00") == []
    assert e.likes == {} and e.notes == []
    plugin._ctx = _FakeCtx(None)
    assert plugin._analyse_turn("thanks", "ok") == []
    plugin._ctx = None
    assert plugin._analyse_turn("thanks", "ok") == []


def test_analyser_feeds_the_llm_the_dims_and_exchange(pe, monkeypatch):
    plugin, e = _plugin(pe, monkeypatch)
    fake = _FakeCtx({"reward": 0, "adjustments": [], "setpoints": [], "notes": []})
    plugin._ctx = fake
    plugin._analyse_turn("I hate long answers", "A long answer")
    call = fake.llm.calls[0]
    assert all(d in call["instructions"] for d in e.v["dims"])
    assert "I hate long answers" in call["input"][0]["text"]
    assert call["purpose"] == "preference-engine.profile"


def test_pre_llm_call_injects_the_profile_context_with_notes(pe, monkeypatch):
    plugin, e = _plugin(pe, monkeypatch)
    assert plugin._on_pre_llm_call(user_message="hello") is None
    e.like("warmth", 2.0)
    e.set_setpoint("autonomy", 0.9)
    e.add_note("prefers concise answers")
    out = plugin._on_pre_llm_call(user_message="hi")
    ctx = out["context"]
    assert "warmth" in ctx and "autonomy" in ctx and "prefers concise answers" in ctx
    assert e.likes["warmth"] == 2.0


def test_notes_persist_and_reset(pe):
    e = pe.PreferenceEngine()
    assert e.add_note("prefers bullet lists") is True
    assert e.add_note("prefers bullet lists") is True
    assert e.notes == ["prefers bullet lists"]
    e.save()
    assert pe.PreferenceEngine.load().notes == ["prefers bullet lists"]
    e.reset()
    assert e.notes == []


def test_prefs_prefer_tool_handler_records_like_and_note(pe, tmp_path, monkeypatch):
    plugin, e = _plugin(pe, monkeypatch)
    out = json.loads(plugin._handle_prefs_prefer({"dim": "warmth", "direction": "like", "amount": 1.0}))
    assert out["ok"] is True and out["likes"] == {"warmth": 1.0}
    out = json.loads(plugin._handle_prefs_prefer({"note": "prefers tables over prose"}))
    assert out["ok"] is True and out["notes"] == ["prefers tables over prose"]
    assert (tmp_path / "state.json").is_file()
    bad = json.loads(plugin._handle_prefs_prefer({"dim": "nope", "direction": "like"}))
    assert bad["ok"] is False


def test_register_exposes_semantic_hooks_and_tools(pe, monkeypatch):
    plugin, _e = _plugin(pe, monkeypatch)
    hooks, tools, cmds = {}, [], []
    ctx = SimpleNamespace(
        register_hook=lambda name, fn: hooks.setdefault(name, fn),
        register_tool=lambda name=None, **k: tools.append(name),
        register_cli_command=lambda name=None, **k: cmds.append(name),
    )
    plugin.register(ctx)
    assert {"on_session_start", "on_session_end", "pre_llm_call", "post_llm_call"} <= set(hooks)
    assert {"prefs_choose", "prefs_step", "prefs_prefer"} <= set(tools)
    assert "prefs" in cmds
