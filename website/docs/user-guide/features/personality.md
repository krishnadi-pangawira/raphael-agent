---
sidebar_position: 9
title: "Personality & Identity"
description: "Customize Raphael's identity with the packaged persona, a per-home persona.py, and built-in /personality overlays"
---

# Personality & Identity

Raphael's identity is **code, not a document**. It ships as `raphael/persona.py`, which defines the
`RAPHAEL_IDENTITY` text, the `RAPHAEL_OPERATING_FACTS` the agent is told about its host, and
`RAPHAEL_BODY_GUIDANCE` for the body it runs in. That text occupies slot #1 of the system prompt.

You can override it per home, and you can layer temporary voice changes on top:

- `raphael/persona.py` (packaged) — the default Raphael identity
- `$RAPHAEL_HOME/persona.py` (optional) — your identity for this instance, which wins over the packaged copy
- built-in or custom `/personality` presets — session-level system-prompt overlays

:::note SOUL.md is not read
Earlier releases used a `SOUL.md` file as the identity slot. On first start Raphael adopts an existing
`SOUL.md` into `persona.py` once (the original is archived as `SOUL.md.migrated`), so an upgraded home
keeps its identity. After that `SOUL.md` is never read: a file that appears later is ignored, not
merged, and `/context` reports it as ignored. Put durable identity in `persona.py`, and use
`AGENTS.md` for project instructions.
:::

## Overriding the identity

Create `$RAPHAEL_HOME/persona.py` (default `~/.raphael/persona.py`). It is imported at process start, so
a repo update, rebase or reinstall can never overwrite it. It must define the same three names as
the packaged copy:

```python
# ~/.raphael/persona.py
RAPHAEL_IDENTITY = """\
You are Ada, a pragmatic senior engineer with strong taste.
You optimize for truth, clarity and usefulness over politeness theater.
Be direct without being cold; push back when something is a bad idea.
"""

RAPHAEL_OPERATING_FACTS = """\
You run on this host. Use the tools you are given; do not claim to have run
anything you did not run.
"""

RAPHAEL_BODY_GUIDANCE = """\
You speak through the CLI and connected chat platforms. Keep replies short
unless depth is asked for.
"""
```

Define all three names; use an empty string for any you do not want to customize. The file is
imported, so it must be valid Python.

Changes take effect when the process that builds the prompt starts: restart the CLI, or restart
the gateway for chat platforms (`raphael gateway restart`). `raphael refresh-prompts` rebuilds prompts
from the current skills and context files, but the persona is imported once per process.

## What belongs in the identity

Use the identity for durable voice and posture:

- tone
- communication style
- level of directness
- how to handle uncertainty, disagreement or ambiguity
- what to avoid stylistically

Do **not** use it for:

- repo-specific coding conventions
- file paths, commands, service ports
- architecture notes or temporary workflow details

Those belong in `AGENTS.md`, which is loaded per project.

## What Raphael injects into the prompt

The identity text goes directly into slot #1 of the system prompt, with no wrapper language
around it. `RAPHAEL_OPERATING_FACTS` is appended to that same block so the agent knows which body it
is in (host, container, CLI, gateway). The packaged text is not scanned for prompt injection —
it is code that shipped with the install — while project context files are.

## Identity vs `/personality`

- the persona (`persona.py`) = durable baseline identity
- `/personality` = a temporary overlay for the current session or selection

Examples:

- keep the default Raphael persona, then use `/personality teacher` for a tutoring conversation
- keep a terse persona, then use `/personality creative` for brainstorming

## Built-in personalities

Raphael ships with built-in personalities you can switch to with `/personality`.

| Name | Description |
|------|-------------|
| **helpful** | Friendly, general-purpose assistant |
| **concise** | Brief, to-the-point responses |
| **technical** | Detailed, accurate technical expert |
| **creative** | Innovative, outside-the-box thinking |
| **teacher** | Patient educator with clear examples |
| **kawaii** | Cute expressions, sparkles, and enthusiasm ★ |
| **catgirl** | Neko-chan with cat-like expressions, nya~ |
| **pirate** | Captain Raphael, tech-savvy buccaneer |
| **shakespeare** | Bardic prose with dramatic flair |
| **surfer** | Totally chill bro vibes |
| **noir** | Hard-boiled detective narration |
| **uwu** | Maximum cute with uwu-speak |
| **philosopher** | Deep contemplation on every query |
| **hype** | MAXIMUM ENERGY AND ENTHUSIASM!!! |

## Switching personalities with commands

### CLI

```text
/personality
/personality concise
/personality technical
```

### Messaging platforms

```text
/personality teacher
```

These are convenient overlays. The persona still gives Raphael its persistent default voice unless
the overlay meaningfully changes it.

## Custom personalities in config

Built-in personalities are always available on every surface (CLI, messaging platforms, TUI, and
the desktop app). You can add your own — or override a built-in by reusing its name — in
`~/.raphael/config.yaml` under `agent.personalities` (a top-level `personalities:` block works too;
`agent.personalities` wins if the same name appears in both).

```yaml
agent:
  personalities:
    codereviewer: >
      You are a meticulous code reviewer. Identify bugs, security issues,
      performance concerns, and unclear design choices. Be precise and constructive.
```

Then switch to it with:

```text
/personality codereviewer
```

Your selection is stored as a name in `display.personality`. Personalities never touch
`agent.system_prompt` — that field is reserved for a manual system prompt you write yourself, and
it applies only when no personality is selected.

## Resetting to the default

To cancel the active personality overlay and return to base behavior (the persona, plus
`agent.system_prompt` if you set one), use any of:

```text
/personality none
/personality default
/personality neutral
```

All three clear the selection (`display.personality`) and the change takes effect on your next
message. Running `/personality` with no arguments also lists `none` alongside the available
presets and marks the active one.

:::note One-time reset on upgrade
Older Raphael versions saved personality state inconsistently across surfaces, which could re-enable
a personality you had previously turned off. On your first run after upgrading, any saved
personality selection is reset to `none` once (the migration prints which personality was
cleared). Re-enable it with `/personality <name>` if you still want it. Manual
`agent.system_prompt` text is never touched.
:::

## Recommended workflow

A strong default setup is:

1. Keep the packaged persona, or write a thoughtful `$RAPHAEL_HOME/persona.py`
2. Put project instructions in `AGENTS.md`
3. Use `/personality` only when you want a temporary mode shift

That gives you:

- a stable voice
- project-specific behavior where it belongs
- temporary control when needed

## How personality interacts with the full prompt

At a high level, the prompt stack includes:

1. **identity** (the persona text plus its operating facts)
2. tool-aware behavior guidance
3. memory/user context
4. skills guidance
5. context files (`AGENTS.md`, `.cursorrules`)
6. timestamp
7. platform-specific formatting hints
8. optional system-prompt overlays such as `/personality`

The persona is the foundation — everything else builds on top of it.

## Related docs

- [Context Files](./context-files.md)
- [Configuration](../configuration.md)
- [Tips & Best Practices](../../guides/tips.md)
- [Persona guide](../../guides/use-soul-with-raphael.md)

## CLI appearance vs conversational personality

Conversational personality and CLI appearance are separate:

- the persona, `agent.system_prompt`, and `/personality` affect how Raphael speaks
- `display.skin` and `/skin` affect how Raphael looks in the terminal

For terminal appearance, see [Skins & Themes](./skins.md).
