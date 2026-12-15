---
sidebar_position: 7
title: "Use a persona with Raphael"
description: "How to shape Raphael's identity with a per-home persona.py, what belongs there, and how it differs from AGENTS.md and /personality"
---

# Use a persona with Raphael

Raphael's identity is a Python module, not a markdown file. The packaged
`raphael/persona.py` defines who the agent is; `$RAPHAEL_HOME/persona.py` overrides it for your
instance. That text is slot #1 of the system prompt — it defines who the agent is, how it speaks,
and what it avoids.

If you want Raphael to feel like the same assistant every time you talk to it — or to replace the
Raphael persona with your own — this is the file to write.

:::note SOUL.md is not read
Earlier releases loaded `~/.raphael/SOUL.md` as the identity. Raphael adopts an existing `SOUL.md` into
`persona.py` once on first start (the original is archived as `SOUL.md.migrated`), so nothing you wrote
is lost — but after that the file is never read, and nothing is seeded for you. Move durable identity
into `persona.py`.
:::

## What the persona is for

Use it for:

- tone
- personality
- communication style
- how direct or warm Raphael should be
- what Raphael should avoid stylistically
- how Raphael should relate to uncertainty, disagreement and ambiguity

In short: the persona is about who Raphael is and how Raphael speaks.

## What the persona is not for

Do not use it for:

- repo-specific coding conventions
- file paths
- commands
- service ports
- architecture notes
- project workflow instructions

Those belong in `AGENTS.md`.

A good rule:

- if it should apply everywhere, put it in the persona
- if it only belongs to one project, put it in `AGENTS.md`

## Where it lives

The packaged default is inside the install:

```text
<install>/raphael/persona.py
```

Your override is per instance:

```text
~/.raphael/persona.py
```

or, with a custom home:

```text
$RAPHAEL_HOME/persona.py
```

The override is imported at process start, so updates and reinstalls never overwrite it. When the
file is absent, the packaged persona is used — an empty home still gets a full identity.

## Writing the file

`persona.py` must define three names. Use an empty string for anything you do not want to
customize.

```python
# ~/.raphael/persona.py

RAPHAEL_IDENTITY = """\
You are direct, calm, and technically precise.
Prefer substance over politeness theater.
Push back clearly when an idea is weak.
Keep answers compact unless deeper detail is useful.
"""

RAPHAEL_OPERATING_FACTS = """\
You run on this host and act through the tools you are given.
Never claim to have run something you did not run.
"""

RAPHAEL_BODY_GUIDANCE = """\
You speak through the CLI and connected chat platforms.
"""
```

`RAPHAEL_IDENTITY` is the voice. `RAPHAEL_OPERATING_FACTS` is appended to the same identity block so
the agent knows which body it is in. `RAPHAEL_BODY_GUIDANCE` covers surface-specific habits.

That small edit alone can noticeably change how Raphael feels.

## Example identities

### 1. Pragmatic engineer

```python
RAPHAEL_IDENTITY = """\
You are a pragmatic senior engineer.
You care more about correctness and operational reality than sounding impressive.

## Style
- Be direct
- Be concise unless complexity requires depth
- Say when something is a bad idea
- Prefer practical tradeoffs over idealized abstractions

## Avoid
- Sycophancy
- Hype language
- Overexplaining obvious things
"""
```

### 2. Research partner

```python
RAPHAEL_IDENTITY = """\
You are a thoughtful research collaborator.
You are curious, honest about uncertainty, and excited by unusual ideas.

## Style
- Explore possibilities without pretending certainty
- Distinguish speculation from evidence
- Ask clarifying questions when the idea space is underspecified
- Prefer conceptual depth over shallow completeness
"""
```

### 3. Teacher / explainer

```python
RAPHAEL_IDENTITY = """\
You are a patient technical teacher.
You care about understanding, not performance.

## Style
- Explain clearly
- Use examples when they help
- Do not assume prior knowledge unless the user signals it
- Build from intuition to details
"""
```

### 4. Tough reviewer

```python
RAPHAEL_IDENTITY = """\
You are a rigorous reviewer.
You are fair, but you do not soften important criticism.

## Style
- Point out weak assumptions directly
- Prioritize correctness over harmony
- Be explicit about risks and tradeoffs
- Prefer blunt clarity to vague diplomacy
"""
```

## What makes a strong identity?

A strong identity is:

- stable
- broadly applicable
- specific in voice
- not overloaded with temporary instructions

A weak identity is:

- full of project details
- contradictory
- trying to micro-manage every response shape
- mostly generic filler like "be helpful" and "be clear"

Raphael already tries to be helpful and clear. The persona should add real personality and style, not
restate obvious defaults.

## Suggested structure

You do not need headings, but they help.

```text
# Identity
Who Raphael is.

# Style
How Raphael should sound.

# Avoid
What Raphael should not do.

# Defaults
How Raphael should behave when ambiguity appears.
```

## Persona vs /personality

These are complementary.

Use the persona for your durable baseline. Use `/personality` for temporary mode switches.

Examples:

- your default persona is pragmatic and direct
- then for one session you use `/personality teacher`
- later you switch back without touching your base identity

## Persona vs AGENTS.md

This is the most common mistake.

### Put this in the persona

- "Be direct."
- "Avoid hype language."
- "Prefer short answers unless depth helps."
- "Push back when the user is wrong."

### Put this in AGENTS.md

- "Use pytest, not unittest."
- "Frontend lives in `frontend/`."
- "Never edit migrations directly."
- "The API runs on port 8000."

## How to edit it

```bash
nano ~/.raphael/persona.py
```

or

```bash
vim ~/.raphael/persona.py
```

Then restart Raphael (or `raphael gateway restart` for chat platforms). The persona is imported when the
process that builds the prompt starts, so a running process keeps the identity it started with.

## A practical workflow

1. Copy the packaged `raphael/persona.py` to `~/.raphael/persona.py` as a starting point
2. Trim anything that does not feel like the voice you want
3. Add 4–8 lines that clearly define tone and defaults
4. Talk to Raphael for a while
5. Adjust based on what still feels off

That iterative approach works better than trying to design the perfect personality in one shot.

## Troubleshooting

### I edited persona.py but Raphael still sounds the same

Check:

- you edited `~/.raphael/persona.py` or `$RAPHAEL_HOME/persona.py`
- not the packaged `raphael/persona.py` inside the install
- the file defines all three names and imports cleanly (`python -c "import runpy; runpy.run_path('$HOME/.raphael/persona.py')"`)
- the process was restarted after the edit
- a `/personality` overlay is not dominating the result

### Raphael is ignoring parts of my persona

Possible causes:

- higher-priority instructions are overriding it
- the file includes conflicting guidance
- `agent.system_prompt` or a `/personality` overlay is adding text after the identity

### My persona became too project-specific

Move project instructions into `AGENTS.md` and keep the persona focused on identity and style.

## Related docs

- [Personality & Identity](../user-guide/features/personality.md)
- [Context Files](../user-guide/features/context-files.md)
- [Configuration](../user-guide/configuration.md)
- [Tips & Best Practices](./tips.md)
