# Make Raphael yours

Raphael was made and modified by lw-xiong and Ciel — Raphael = d/dx Ciel.

Five places cover almost every change. Each is data or a small config file — none of
it requires touching the agent loop.

State lives under `~/.raphael/` (or `$RAPHAEL_HOME` when set).

## 1. Identity

Raphael's identity is three string constants read as literals — no code runs:

- `RAPHAEL_IDENTITY` — who the agent is (system prompt head).
- `RAPHAEL_OPERATING_FACTS` — optional host facts (empty by default).
- `RAPHAEL_BODY_GUIDANCE` — what to tell the model about the harness.

Override per home: copy [`examples/persona.py`](examples/persona.py) to
`~/.raphael/persona.py` and edit the strings. Delete the file to fall back to the
packaged identity in `raphael/persona_packaged.py`.

`/personality <name>` layers a per-session style on top without touching the identity.

## 2. Look

Skins are pure data.

```bash
raphael skin list                 # built-ins: default (gold), ares, mono, slate, daylight, …
raphael skin use daylight         # switch the active skin (live within ~1s)
raphael skin set ui_accent '#E8B923'   # tweak one colour of the active skin
```

- Per-user skin: `~/.raphael/skins/<name>.yaml` (inherit from `default`; see
  `website/docs/user-guide/features/skins.md`).
- Packaged default: `raphael_cli/skin_engine.py` → `_BUILTIN_SKINS["default"]`.
- Banner art colours: `raphael_cli/banner.py` → `_HERO_INK`.

## 3. Autonomy & governance

Every terminal command is classified by `raphael/governance.py` (Rust hot path in
`native/governance-engine` when built): `reversible`, `publish`, `irreversible`,
`denied`. `approvals.governance.level` dials how much runs without asking:

| Level | Name | Behaviour |
|---|---|---|
| 0 | observer | no command runs — every action blocked |
| 1 | advisor | every command confirms |
| 2 (default) | assistant | reversible silent; irreversible and publish confirm |
| 3 | operator | publish silent too; irreversible confirms |
| 4 | delegate | nothing from governance confirms |

Hard denies (`approvals.deny`, `approvals.governance.deny`) never lift and
upstream dangerous-pattern detectors still apply at every level. Levels tune only the
verdict — see [`examples/config.yaml`](examples/config.yaml) for a starting block.

Engine tests: `tests/raphael/test_raphael_body.py`. `raphael doctor` reports whether
the Rust engine is the active backend.

## 4. Preferences

The preference engine (`preferences/engine.py`, plugin in
`plugins/preference-engine/`) ranks candidate actions by salience and adapts to the user's liking.

- Tune dimensions/weights in `preferences/values.json`.
- `raphael prefs like <dim> [amount]` / `raphael prefs dislike <dim> [amount]` — the user's
  explicit preference, kept as a bias on that dimension's weight (saved in `state.json`).
- `raphael prefs set <dim> 0..1` — what the user wants for that dimension (homeostatic setpoint).
- `raphael prefs reset` — drop learned weights, likes and setpoints.
- `raphael prefs status`, `raphael prefs step KEY REWARD DV_CSV`, `raphael prefs roundtrip`.
- Autonomous: after each turn the plugin asks the user's active model (`ctx.llm`, semantic — no
  keyword lists) what the user liked or disliked in the exchange and how satisfied they seem; it
  turns that into likes/dislikes, setpoints, free-text notes ("prefers concise answers") and a
  reward for the last action `prefs_choose` ranked first. `raphael prefs note "text"` adds a note
  by hand.
- In conversation, the plugin's `prefs_prefer` tool records the same thing when the user states a
  preference (`dim` + `direction` and/or a free-text `note`).
- Each turn the current profile is passed to the model as context, so it follows what the user
  likes (`user preference profile: warmth ↑ (+2); prefers concise answers`).
- Enable the plugin per home: `plugins.enabled: [preference-engine]` in
  `~/.raphael/config.yaml`.

## 5. Capability

- **Plugin**: `~/.raphael/plugins/<name>/plugin.yaml` + `__init__.py` registering
  tools/hooks/CLI commands through `ctx` (`plugins/AGENTS.md`).
- **Skill**: `~/.raphael/skills/<name>/SKILL.md` with frontmatter — procedural memory
  the agent loads when relevant (`skills/AGENTS.md`).
- **Tools & config**: `website/docs/developer-guide/adding-tools.md`,
  `website/docs/user-guide/configuration.md`.
