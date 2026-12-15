"""preference-engine plugin — harness integration for preferences/.

Hooks: on_session_start loads engine state (resumes across sessions),
on_session_end persists it atomically, pre_llm_call hands the model the current
profile as this turn's context, and post_llm_call profiles the exchange
semantically through ctx.llm (the user's active model decides what the user likes —
no keyword lists) in a scoped background thread, then applies likes/setpoints/notes
and a reward for the last action prefs_choose ranked first. All calls go through
SafeEngine, so a broken state file or engine bug can never raise into the agent loop.

CLI: `raphael prefs status` / `raphael prefs step KEY REWARD DV_CSV` / `raphael prefs like DIM [N]` /
`raphael prefs dislike DIM [N]` / `raphael prefs set DIM 0..1` / `raphael prefs reset` /
`raphael prefs roundtrip`.
Rewards are fed explicitly via `step` (e.g. after user feedback) — the loop
itself never fabricates a reward signal. `like`/`dislike`/`set` record the user's own
preferences directly (weight bias / homeostatic setpoint), so the engine adapts to their liking.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

_PREFS = Path(__file__).resolve().parents[2] / "preferences"

_engine = None
_engine_mod = None
_ctx = None
_last_candidate = None  # {"key", "delta_v"} of the last action prefs_choose ranked first


def _mod():
    """Load ``engine.py`` by path. ``sys.path`` must stay clean: that directory's ``cli.py`` shadowed
    the real ``cli`` module for every importer in this process (gateway file drops broke on it)."""
    global _engine_mod
    if _engine_mod is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location("raphael_preference_engine", _PREFS / "engine.py")
        if spec is None or spec.loader is None:
            raise ImportError(f"no importable engine.py under {_PREFS}")
        _engine_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_engine_mod)
    return _engine_mod


def _eng():
    """Lazy SafeEngine singleton. Import/load failures degrade to a fresh engine."""
    global _engine
    if _engine is None:
        _engine = _mod().SafeEngine()
    return _engine


def _on_session_start(**kwargs):
    _eng()


def _on_session_end(**kwargs):
    _eng().save()


def _profile_schema() -> dict:
    return {
        "type": "object",
        "properties": {
            "reward": {"type": "number",
                       "description": "how pleased the user seems with the assistant's reply, -1..1; 0 = no signal"},
            "adjustments": {"type": "array", "items": {"type": "object", "properties": {
                "dim": {"type": "string"}, "direction": {"type": "string", "enum": ["like", "dislike"]},
                "strength": {"type": "number"}}, "required": ["dim", "direction"]}},
            "setpoints": {"type": "array", "items": {"type": "object", "properties": {
                "dim": {"type": "string"}, "value": {"type": "number"}}, "required": ["dim", "value"]}},
            "notes": {"type": "array", "items": {"type": "string"},
                      "description": "short standing preferences in the user's own terms"},
        },
        "required": ["reward", "adjustments", "setpoints", "notes"],
    }


def _apply_profile(data: dict, eng) -> list:
    """Write a profiler verdict into the engine: likes, setpoints, notes, reward. Saves if anything applied."""
    applied = []
    for a in data.get("adjustments") or []:
        if not isinstance(a, dict):
            continue
        direction = str(a.get("direction", "like")).lower()
        try:
            strength = float(a.get("strength", 1.0))
        except (TypeError, ValueError):
            strength = 1.0
        dim = a.get("dim", "")
        ok = eng.like(dim, strength) if direction == "like" else eng.dislike(dim, strength)
        if ok:
            applied.append(f"{direction}:{dim}")
    for s in data.get("setpoints") or []:
        if isinstance(s, dict) and eng.set_setpoint(s.get("dim", ""), s.get("value", 0.5)):
            applied.append(f"set:{s.get('dim')}")
    for n in data.get("notes") or []:
        if isinstance(n, str) and n.strip() and eng.add_note(n):
            applied.append(f"note:{n.strip()[:40]}")
    try:
        reward = float(data.get("reward", 0.0))
    except (TypeError, ValueError):
        reward = 0.0
    if reward and _last_candidate:
        eng.td_update(_last_candidate["key"], _last_candidate["delta_v"], reward)
        applied.append(f"reward:{reward:+g}")
    if applied:
        eng.save()
    return applied


def _analyse_turn(user_message: str, assistant_response: str) -> list:
    """Semantic preference profiling through the host's LLM lane — no keyword lists.

    Asks the user's active model what the user liked/disliked in the exchange and how satisfied
    they seem, then applies the verdict. Never raises.
    """
    ctx = _ctx
    if ctx is None or not isinstance(user_message, str) or not user_message.strip():
        return []
    try:
        eng = _eng()
        dims = ", ".join((getattr(eng, "v", {}) or {}).get("dims", []))
        instructions = (
            "You are the preference profiler for an AI agent. Read the user's message and the "
            "assistant's reply. Judge semantically — never by fixed keywords — what the user likes or "
            "dislikes about how the assistant behaves, and how satisfied they are with the reply.\n"
            f"Value dimensions: {dims}.\n"
            "- adjustments: standing likes (direction=like, raise the weight) or dislikes "
            "(direction=dislike) with strength 0.1..2, only for dimensions the exchange clearly shows;\n"
            "- setpoints: what the user wants a dimension to be (0..1), only when clearly stated;\n"
            "- notes: short standing preferences in the user's own terms that no dimension captures "
            "(e.g. 'prefers concise answers', 'dislikes emojis'); only real, reusable preferences;\n"
            "- reward: -1..1 satisfaction with the assistant's latest reply (praise/correction/"
            "frustration), 0 when there is no signal.\n"
            "Return empty arrays and reward 0 when the exchange carries no preference signal."
        )
        result = ctx.llm.complete_structured(
            instructions=instructions,
            input=[{"type": "text",
                    "text": f"User message:\n{user_message}\n\nAssistant reply:\n{str(assistant_response or '')[:4000]}"}],
            json_schema=_profile_schema(), temperature=0.0, max_tokens=400,
            purpose="preference-engine.profile",
        )
        parsed = getattr(result, "parsed", None)
        if not isinstance(parsed, dict):
            return []
        return _apply_profile(parsed, eng)
    except Exception:
        return []


def _profile_context() -> str:
    """One line telling the model what the user likes, from the engine's own state."""
    eng = _eng()
    parts = []
    likes = getattr(eng, "likes", {}) or {}
    for dim, bias in likes.items():
        if abs(bias) > 1e-9:
            parts.append(f"{dim} {'↑' if bias > 0 else '↓'} ({bias:+g})")
    dims = (getattr(eng, "v", {}) or {}).get("dims", [])
    sett = getattr(eng, "s", []) or []
    for i, dim in enumerate(dims):
        if i < len(sett) and abs(sett[i] - 0.5) > 1e-9:
            parts.append(f"{dim} setpoint {sett[i]:g}")
    for note in getattr(eng, "notes", []) or []:
        parts.append(str(note))
    if not parts:
        return ""
    return ("User preference profile (adapt to their liking): " + "; ".join(parts)
            + ". When the user states a new preference, record it with prefs_prefer.")


def _on_pre_llm_call(user_message=None, **_kwargs):
    """Hand the model the current preference profile as this turn's context (no system-prompt change)."""
    try:
        line = _profile_context()
        return {"context": line} if line else None
    except Exception:
        return None


def _on_post_llm_call(user_message=None, assistant_response=None, **_kwargs):
    """After each turn, profile the exchange semantically in a scoped background thread."""
    try:
        if not isinstance(user_message, str) or not user_message.strip():
            return None
        from agent.memory_provider import spawn_context_thread
        t = spawn_context_thread(
            _analyse_turn, name="preference-engine-profile",
            args=(user_message, str(assistant_response or "")),
        )
        t.start()
    except Exception:
        pass
    return None


def _setup_prefs(subparser) -> None:
    subs = subparser.add_subparsers(dest="prefs_cmd", required=True)
    subs.add_parser("status", help="show h, s, w, likes, notes, t, |V|")
    p_step = subs.add_parser("step", help="record a TD update: step KEY REWARD DV_CSV")
    p_step.add_argument("key")
    p_step.add_argument("reward", type=float)
    p_step.add_argument("dv_csv", help="comma-separated delta-V vector")
    p_like = subs.add_parser("like", help="the user likes DIM: raise its weight (default amount 1.0)")
    p_like.add_argument("dim")
    p_like.add_argument("amount", nargs="?", type=float, default=1.0)
    p_dislike = subs.add_parser("dislike", help="the user dislikes DIM: lower its weight")
    p_dislike.add_argument("dim")
    p_dislike.add_argument("amount", nargs="?", type=float, default=1.0)
    p_set = subs.add_parser("set", help="set what the user wants for DIM (setpoint 0..1)")
    p_set.add_argument("dim")
    p_set.add_argument("value", type=float)
    p_note = subs.add_parser("note", help="record a free-text standing preference")
    p_note.add_argument("text")
    subs.add_parser("reset", help="drop learned weights, likes, setpoints and notes")
    subs.add_parser("roundtrip", help="save + reload, print whether state survived exactly")


def _prefs_command(args) -> int:
    eng = _eng().eng
    cmd = getattr(args, "prefs_cmd", "status")
    if cmd == "status":
        print(json.dumps({"t": eng.t, "dims": eng.v["dims"], "likes": eng.likes,
                          "notes": eng.notes, "h": eng.h, "s": eng.s,
                          "w": [round(x, 6) for x in eng.w],
                          "V_entries": len(eng.V)}, indent=2))
    elif cmd == "step":
        dv = [float(x) for x in args.dv_csv.split(",")]
        delta, _ = eng.td_update(args.key, dv, args.reward)
        eng.save()
        print(json.dumps({"key": args.key, "delta": delta, "t": eng.t}))
    elif cmd in ("like", "dislike"):
        ok = eng.like(args.dim, args.amount) if cmd == "like" else eng.dislike(args.dim, args.amount)
        if not ok:
            print(json.dumps({"error": f"unknown dim {args.dim!r}; dims: {eng.v['dims']}"}))
            return 2
        eng.save()
        print(json.dumps({"likes": eng.likes, "w": [round(x, 6) for x in eng.w]}))
    elif cmd == "set":
        if not eng.set_setpoint(args.dim, args.value):
            print(json.dumps({"error": f"unknown dim {args.dim!r} or bad value; dims: {eng.v['dims']}"}))
            return 2
        eng.save()
        print(json.dumps({"s": eng.s}))
    elif cmd == "note":
        eng.add_note(args.text)
        eng.save()
        print(json.dumps({"notes": eng.notes}))
    elif cmd == "reset":
        eng.reset()
        eng.save()
        print(json.dumps({"reset": True, "s": eng.s, "w": [round(x, 6) for x in eng.w]}))
    elif cmd == "roundtrip":
        before = (eng.logits, eng.likes, eng.notes, eng.h, eng.s, eng.V, eng.t)
        eng.save()
        eng2 = _mod().PreferenceEngine.load()
        after = (eng2.logits, eng2.likes, eng2.notes, eng2.h, eng2.s, eng2.V, eng2.t)
        print(json.dumps({"roundtrip_exact": before == after}))
    return 0


_CANDIDATE = {
    "type": "object",
    "properties": {
        "key": {"type": "string", "description": "state|action key"},
        "delta_v": {"type": "array", "items": {"type": "number"},
                    "description": "per-dim delta-V vector (len must match engine dims)"},
        "action_dims": {"type": "array", "items": {"type": "integer"},
                        "description": "dims this action touches (salience drive)"},
        "destructive": {"type": "boolean", "description": "optional; auto-detected from key too"},
    },
    "required": ["key", "delta_v", "action_dims"],
}

_PREFS_CHOOSE_SCHEMA = {
    "type": "object",
    "properties": {
        "candidates": {"type": "array", "items": _CANDIDATE,
                       "description": "candidate actions to rank by salience"},
        "confirmed": {"type": "boolean", "default": False,
                      "description": "set true only after explicit user confirmation; required for destructive top choice"},
    },
    "required": ["candidates"],
}

_PREFS_STEP_SCHEMA = {
    "type": "object",
    "properties": {
        "key": {"type": "string"},
        "reward": {"type": "number", "description": "real scalar reward (e.g. user feedback), not fabricated"},
        "dv": {"type": "array", "items": {"type": "number"}, "description": "delta-V vector"},
    },
    "required": ["key", "reward", "dv"],
}


def _handle_prefs_choose(args: dict, **_kw) -> str:
    eng = _eng().eng
    cands = args.get("candidates") or []
    destructive_names = eng.v.get("destructive_actions", [])
    for c in cands:
        if any(name in str(c.get("key", "")) for name in destructive_names):
            c["destructive"] = True
    chosen = eng.choose(cands, confirmed=bool(args.get("confirmed")))
    global _last_candidate
    if chosen is not None:
        _last_candidate = {"key": chosen["key"], "delta_v": chosen["delta_v"]}
    ranked = sorted(
        ((eng.salience(c["delta_v"], c.get("action_dims", [])), c["key"]) for c in cands),
        reverse=True)
    if chosen is None:
        top = ranked[0][1] if ranked else None
        refused = bool(cands) and bool(
            not args.get("confirmed") and any(
                c.get("destructive") and c["key"] == top for c in cands))
        return json.dumps({"chosen": None,
                           "refused": "destructive top choice needs confirmed=true" if refused else "no candidates",
                           "ranking": [k for _, k in ranked]})
    return json.dumps({"chosen": chosen["key"],
                       "ranking": [k for _, k in ranked]})


_PREFS_PREFER_SCHEMA = {
    "type": "object",
    "properties": {
        "dim": {"type": "string", "description": "value dimension (see prefs status dims); omit when only recording a note"},
        "direction": {"type": "string", "enum": ["like", "dislike"],
                      "description": "user likes (raise weight) or dislikes (lower weight) this dimension"},
        "amount": {"type": "number", "description": "optional strength, default 1.0"},
        "note": {"type": "string",
                 "description": "free-text standing preference in the user's own terms (e.g. 'prefers concise answers') for anything a dimension does not capture"},
    },
}


def _handle_prefs_prefer(args: dict, **_kw) -> str:
    eng = _eng()
    out = {}
    note = args.get("note")
    if isinstance(note, str) and note.strip():
        eng.add_note(note)
        out["notes"] = eng.notes
    dim = args.get("dim")
    if dim:
        direction = str(args.get("direction") or "like").lower()
        amount = args.get("amount", 1.0)
        ok = eng.like(dim, amount) if direction == "like" else eng.dislike(dim, amount)
        if not ok:
            return json.dumps({"ok": False, "error": f"unknown dim {dim!r}; dims: {eng.v['dims']}"})
        out.update({"dim": dim, "direction": direction,
                    "likes": eng.likes, "w": [round(x, 6) for x in eng.w]})
    elif "notes" not in out:
        return json.dumps({"ok": False, "error": "provide dim+direction and/or note"})
    eng.save()
    out["ok"] = True
    return json.dumps(out)


def _handle_prefs_step(args: dict, **_kw) -> str:
    eng = _eng().eng
    delta, _ = eng.td_update(args.get("key", ""), args.get("dv") or [], args.get("reward", 0.0))
    eng.save()
    return json.dumps({"key": args.get("key"), "delta": delta, "t": eng.t})


def register(ctx) -> None:
    global _ctx
    _ctx = ctx
    ctx.register_hook("on_session_start", _on_session_start)
    ctx.register_hook("on_session_end", _on_session_end)
    ctx.register_hook("pre_llm_call", _on_pre_llm_call)
    ctx.register_hook("post_llm_call", _on_post_llm_call)
    ctx.register_tool(
        name="prefs_choose", toolset="preference_engine",
        schema={"name": "prefs_choose", "description":
                "Rank candidate actions with the Lean-verified preference engine (salience = sigmoid(beta*V + kappa*deficit over touched dims)). "
                "Returns the argmax key; a destructive top choice is refused unless confirmed=true.",
                "parameters": _PREFS_CHOOSE_SCHEMA},
        handler=_handle_prefs_choose, emoji="⚖️")
    ctx.register_tool(
        name="prefs_step", toolset="preference_engine",
        schema={"name": "prefs_step", "description":
                "Record one TD update in the preference engine with a real reward (e.g. explicit user feedback). Persists atomically.",
                "parameters": _PREFS_STEP_SCHEMA},
        handler=_handle_prefs_step, emoji="📈")
    ctx.register_tool(
        name="prefs_prefer", toolset="preference_engine",
        schema={"name": "prefs_prefer", "description":
                "Record the user's own preference so the preference engine adapts to them: a value dimension (dim + direction like/dislike) "
                "and/or a free-text note in the user's terms (e.g. 'prefers concise answers'). "
                "Call when the user states a preference in conversation. Persists atomically.",
                "parameters": _PREFS_PREFER_SCHEMA},
        handler=_handle_prefs_prefer, emoji="💛")
    ctx.register_cli_command(
        name="prefs",
        help="Preference/desire engine: status, step, like/dislike, set, note, reset, roundtrip",
        setup_fn=_setup_prefs,
        handler_fn=_prefs_command,
        description="Inspect and update the Lean-verified preference engine (preferences/).",
    )
