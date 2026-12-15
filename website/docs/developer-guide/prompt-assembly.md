---
sidebar_position: 5
title: "Prompt Assembly"
description: "How Raphael builds the system prompt, preserves cache stability, and injects ephemeral layers"
---

# Prompt Assembly

Raphael deliberately separates:

- **cached system prompt state**
- **ephemeral API-call-time additions**

This is one of the most important design choices in the project because it affects:

- token usage
- prompt caching effectiveness
- session continuity
- memory correctness

Primary files:

- `run_agent.py`
- `agent/prompt_builder.py`
- `tools/memory_tool.py`

## Cached system prompt layers

The cached system prompt is assembled as three ordered tiers (see `agent/system_prompt.py`):

1. **stable** — identity (`persona.py` or the packaged persona), tool/model guidance, coding operating brief
2. **context** — caller-supplied `system_message`, project context files (`.raphael.md` / `AGENTS.md` / `CLAUDE.md` / `.cursorrules`), then the worktree-dependent git workspace snapshot, operator instructions and platform hints
3. **volatile** — skills index, built-in memory snapshot (`MEMORY.md`), user profile snapshot (`USER.md`), external memory-provider block, timestamp/session/model/provider line, then runtime environment hints (host / home / **current working directory**)

The final system prompt is then joined as: `stable` → `context` → `volatile`.

This ordering matters for precedence discussions:
- skills are part of the **stable** tier
- memory/profile snapshots are part of the **volatile** tier
- both are still in the cached system prompt (they are not injected as ad-hoc mid-turn overlays)

Inside the context tier the shared project files come **before** anything naming the current worktree.
Sessions of one project running in different git worktrees then share a prompt prefix covering the whole
context block, instead of stopping at the first cwd-dependent line — that prefix is what a longest-prefix
provider cache reuses. A session with no workspace snapshot keeps its trailing guidance in the stable
tier; the runtime environment block always ends the volatile tier.

Consequence for stored prompts: `_stored_prompt_matches_runtime()` (`agent/conversation_loop.py`) reads
the first host-info paragraph after the rendered `# Raphael runtime environment` boundary, with a
closing marker at the absolute end distinguishing this layout from legacy prose quoting the heading.
The runtime boundary follows all project, operator, memory and plugin text, so examples in those
blocks do not masquerade as the runtime cwd. Model/provider are read before the runtime boundary,
excluding embedder descriptions. `Platform:` is deliberately not an identity field: a surface switch
(desktop ↔ TUI) keeps the stored bytes and delivers the current surface's guidance as a one-shot note on
the per-turn user-message channel (`agent/surface_switch.py`), so the cached prefix survives (#104414). The
`<available_skills>` index is kept the same way: every turn compares it with the index the session would
build now (`agent/skills_index_delta.py`, called from `build_turn_context` so long-lived CLI/TUI/Desktop
agents are covered, not only prompt restores), and a difference (new index rows, removed names) rides
the same one-shot note channel, sent only when the difference changes. The in-process index cache is
keyed on the skill files' signatures, so a change written by another process is seen too. The index
itself converges at the next rebuild boundary (compaction). Legacy prompts retain their original
host-before-context anchor, so prompts persisted before the reorder still validate.

When `skip_context_files` is set (e.g., subagent delegation), the persona is still the identity: `skip_context_files` drops project context and memory, not who the agent is.

### Concrete example: assembled system prompt

Here is a simplified view of what the final system prompt looks like when all layers are present (comments show the source of each section):

```
# Layer 1: Agent Identity (from ~/.raphael/persona.py, else raphael/persona_packaged.py)
You are Raphael, an AI assistant created by Nous Research.
You are an expert software engineer and researcher.
You value correctness, clarity, and efficiency.
...

# Layer 2: Tool-aware behavior guidance
Task-learned procedures, pitfalls, and task-specific preferences belong
in skills. Memory is the narrow exception for facts that apply to EVERY
session regardless of task. Skill-writing instructions appear here only
when skill_manage is available; its absence does not widen memory's scope.
...
When the user references something from a past conversation or you
suspect relevant cross-session context exists, use session_search
to recall it before asking them to repeat themselves.

# Tool-use enforcement (for GPT/Codex models only)
You MUST use your tools to take action — do not describe what you
would do or plan to do without actually doing it.
...

# Layer 3: Honcho static block (when active)
[Honcho personality/context data]

# Layer 4: Optional system message (from config or API)
[User-configured system message override]

# Layer 5: Frozen MEMORY snapshot
## Persistent Memory
- User prefers Python 3.12, uses pyproject.toml
- Default editor is nvim
- Working on project "atlas" in ~/code/atlas
- Timezone: US/Pacific

# Layer 6: Frozen USER profile snapshot
## User Profile
- Name: Alice
- GitHub: alice-dev

# Layer 7: Skills index
## Skills (mandatory)
Before replying, scan the skills below. If one clearly matches
your task, load it with skill_view(name) and follow its instructions.
...
<available_skills>
  software-development:
    - code-review: Structured code review workflow
    - test-driven-development: TDD methodology
  research:
    - arxiv: Search and summarize arXiv papers
</available_skills>

# Layer 8: Context files (from project directory)
# Project Context
The following project context files have been loaded and should be followed:

## AGENTS.md
This is the atlas project. Use pytest for testing. The main
entry point is src/atlas/main.py. Always run `make lint` before
committing.

# Layer 9: Timestamp + session
Current time: 2026-03-30T14:30:00-07:00
Session: abc123

# Layer 10: Platform hint
You are a CLI AI Agent. Try not to use markdown but simple text
renderable inside a terminal.
```

## Customizing platform hints

The platform hint (Layer 10 above) is the per-surface guidance Raphael
injects for Telegram, WhatsApp, Slack, CLI, and other platforms — for
example "you are on a terminal, avoid Markdown." The built-in defaults
live in `PLATFORM_HINTS` (`agent/system_prompt.py`); plugin-provided
platforms supply theirs through the platform registry.

An administrator can append to or replace a single platform's hint from
`config.yaml` via the top-level `platform_hints` key, without touching
any other platform:

```yaml
platform_hints:
  whatsapp:
    append: >
      When tabular output would be useful, invoke the table_formatting
      skill instead of emitting a Markdown table.
  slack:
    replace: "You are on Slack. Keep responses tight and avoid wide tables."
  telegram: "Prefer short messages; split long answers."   # shorthand = append
```

- `append` — keep the built-in hint and add the extra text after it.
- `replace` — substitute the built-in hint entirely.
- A bare string — shorthand for `append`.
- `replace` wins over `append` when both are present.
- A malformed entry is ignored defensively and falls back to the
  unmodified default, so a bad config value can never break prompt
  assembly or leak across platforms.

Cron jobs run as platform `cron`, but their final response lands on the
job's `deliver` channel, so a cron agent's prompt also carries that
channel's hint (built-in text plus its `platform_hints.<channel>`
override) under a `Delivery destination (<channel>):` line. A
`platform_hints.slack.append` therefore reaches Slack-delivered scheduled
jobs as well as live Slack chats; `platform_hints.cron` still governs the
cron paragraph itself.

The override is resolved when the system prompt is built (session start,
and again on compaction since that rebuilds the prompt). It produces a
byte-stable hint for a fixed config, so it lives in the **stable** tier
alongside the built-in hint and does not break prompt caching — it is
not a live mid-session mutation of a frozen prompt.

## How the persona appears in the prompt

Raphael's identity is code. The packaged text lives in `raphael/persona_packaged.py`; a home may override it
with `~/.raphael/persona.py`, which is parsed (never imported) so a profile directory cannot execute code
inside the gateway. `raphael/persona.py::load_identity()` resolves the override for the agent's own home
and re-reads it when its mtime/size changes, so `raphael sessions refresh-prompts` adopts an edited
identity on the next turn.

```python
# From raphael/persona.py (simplified)
def load_identity(home, *, default=None):
    path = Path(home) / "persona.py"
    found = _literal_assignments(path.read_text(encoding="utf-8-sig"))
    packaged = (RAPHAEL_IDENTITY, RAPHAEL_OPERATING_FACTS, RAPHAEL_BODY_GUIDANCE)
    return (
        found.get("RAPHAEL_IDENTITY", default or packaged[0]),
        found.get("RAPHAEL_OPERATING_FACTS", packaged[1]),
        found.get("RAPHAEL_BODY_GUIDANCE", packaged[2]),
    )
```

`agent/system_prompt.py::_identity_parts()` joins `RAPHAEL_IDENTITY` with `RAPHAEL_OPERATING_FACTS` for the
stable tier. `agent/prompt_builder.py` re-exports the identity as `DEFAULT_AGENT_IDENTITY` for the
surfaces that need a bare string (transports, codex), and `load_soul_md()` is a permanent `None`.

With no override, the packaged persona applies — a bare home is still Raphael, never an empty identity.
A `SOUL.md` from an older release is adopted into `persona.py` once at home init (`raphael_cli.persona_home.adopt_legacy_soul`) and archived; after that it is not read, and `/context` reports a new one as ignored.

## How context files are injected

`build_context_files_prompt()` uses a **priority system** — only one project context type is loaded (first match wins):

```python
# From agent/prompt_builder.py (simplified)
def build_context_files_prompt(cwd=None, skip_soul=False):
    cwd_path = Path(cwd).resolve()

    # Priority: first match wins — only ONE project context loaded
    project_context = (
        _load_raphael_md(cwd_path)       # 1. .raphael.md / RAPHAEL.md (walks to git root)
        or _load_agents_md(cwd_path)    # 2. AGENTS.md (cwd only)
        or _load_claude_md(cwd_path)    # 3. CLAUDE.md (cwd only)
        or _load_cursorrules(cwd_path)  # 4. .cursorrules / .cursor/rules/*.mdc
    )

    sections = []
    if project_context:
        sections.append(project_context)

    # No identity file here: the persona is the identity slot, not a context file.

    if not sections:
        return ""

    return (
        "# Project Context\n\n"
        "The following project context files have been loaded "
        "and should be followed:\n\n"
        + "\n".join(sections)
    )
```

### Context file discovery details

| Priority | Files | Search scope | Notes |
|----------|-------|-------------|-------|
| 1 | `.raphael.md`, `RAPHAEL.md` | CWD up to git root | Raphael-native project config |
| 2 | `AGENTS.md` | CWD only | Common agent instruction file |
| 3 | `CLAUDE.md` | CWD only | Claude Code compatibility |
| 4 | `.cursorrules`, `.cursor/rules/*.mdc` | CWD only | Cursor compatibility |

All context files are:
- **Security scanned** — checked for prompt injection patterns (invisible unicode, "ignore previous instructions", credential exfiltration attempts). A hit replaces the file with a `[BLOCKED: …]` marker. The persona is not a context file and is not scanned here: it is code the user chose to run, and it is parsed rather than executed.
- **Truncated** — capped at `context_file_max_chars` characters using a 70/20 head/tail split with a truncation marker. The cap scales with the model's context window (20,000-char floor, 500K ceiling); an explicit `context_file_max_chars` in `config.yaml` always wins.
- **YAML frontmatter stripped** — `.raphael.md` frontmatter is removed (reserved for future config overrides)

## API-call-time-only layers

These are intentionally *not* persisted as part of the cached system prompt:

- `ephemeral_system_prompt`
- prefill messages
- gateway-derived session context overlays
- later-turn Honcho/external recall injected into the current-turn user message

`pre_llm_call` plugin context also lands in this API-call-time path: it is appended to the current turn's **user message**, not written into the cached system prompt. When multiple plugins return context, Raphael concatenates those context blocks (see [Hooks → `pre_llm_call`](../user-guide/features/hooks.md#pre_llm_call)).

This separation keeps the stable prefix stable for caching.

## Memory snapshots

Local memory and user profile data are captured in the system prompt's **volatile tier**. Mid-session writes update disk state but do not mutate the already-built cached system prompt until a rebuild path runs (new session, or explicit invalidation/rebuild flow such as compression-triggered rebuild).

## Context files

`agent/prompt_builder.py` scans and sanitizes project context files using a **priority system** — only one type is loaded (first match wins):

1. `.raphael.md` / `RAPHAEL.md` (walks to git root)
2. `AGENTS.md` (CWD at startup; subdirectories discovered progressively during the session via `agent/subdirectory_hints.py`)
3. `CLAUDE.md` (CWD only)
4. `.cursorrules` / `.cursor/rules/*.mdc` (CWD only)

The persona (`persona.py`) is loaded separately for the identity slot and is never a context file, so it cannot appear twice. `load_soul_md()` remains as a permanent `None` for callers that still ask.

Long files are truncated before injection.

## Skills index

The skills system contributes a compact skills index to the prompt when skills tooling is available.

## Supported prompt customization surfaces

Most users should treat `agent/prompt_builder.py` as implementation code, not a configuration surface. The supported customization path is to change the prompt inputs Raphael already loads, rather than editing Python templates in place.

### Use these surfaces first

- `~/.raphael/persona.py` — override the packaged identity with your own persona and standing behavior.
- `~/.raphael/MEMORY.md` and `~/.raphael/USER.md` — provide durable cross-session facts and user profile data that should be snapshotted into new sessions.
- Project context files such as `.raphael.md`, `RAPHAEL.md`, `AGENTS.md`, `CLAUDE.md`, or `.cursorrules` — inject repo-specific working rules.
- Skills — package reusable workflows and references without editing core prompt code.
- Optional system prompt config / API overrides — add deployment-specific instruction text without forking Raphael.
- Ephemeral overlays such as `RAPHAEL_EPHEMERAL_SYSTEM_PROMPT` or prefill messages — add turn-scoped guidance that should not become part of the cached prompt prefix.

### When to edit code instead

Edit `agent/prompt_builder.py` only if you are intentionally maintaining a fork or contributing upstream behavior changes. That file assembles the prompt plumbing, cache boundaries, and injection order for every session. Direct edits there are global product changes, not per-user prompt customization.

In other words:

- if you want a different assistant identity, edit `persona.py`
- if you want different repo rules, edit project context files
- if you want reusable operating procedures, add or modify skills
- if you want to change how Raphael assembles prompts for everyone, change Python and treat it as a code contribution

## Reviewing changes to the prompt surface

The **prompt surface** is what a stock install sends before the first user message: the system prompt and the `tools[]` array. A one-line code change can rewrite either without the diff showing it. A guidance constant can move tiers, a toolset can gain a tool, or a schema rewriter can edit a description. So the rendered surface is committed and reviewed like code:

- `scripts/ci/prompt_surface.py render` builds the surface through the production assembly code (`build_system_prompt_parts` and the agent's own `tools[]`) and writes it to `tests/fixtures/prompt_surface/`. It renders nine surfaces: `cli` with four model families (the model name gates guidance and the patch dialect), `cli` inside a code workspace, `desktop`, `telegram`, `discord` and `cron`. The render uses a fresh home. The clock, host OS, network, tool availability and machine paths are pinned, so a laptop and CI produce the same bytes. Every registered tool counts as available, so credential-gated schemas get reviewed too.
- `tests/ci/test_prompt_surface.py` fails when the committed snapshot is stale. A PR that changes the surface carries the regenerated snapshot, and reviewers read the real prompt text and schemas in the Files tab.
- The **Prompt surface diff** CI job posts a per-surface summary to the PR review comment: token deltas, prompt hunks, and added or removed tools and parameters.
- Changes under `tests/fixtures/prompt_surface/` need **an approval from raphael-agent-core** before they can merge.

Regenerate after any change that moves the surface:

```bash
scripts/run-in-raphael-env python scripts/ci/prompt_surface.py render
```

User-side customization (`persona.py`, context files, skills you install, `platform_hints`, `agent.*` guidance toggles) never touches the snapshot. The render uses stock defaults and only bundled skills.

## Why prompt assembly is split this way

The architecture is intentionally optimized to:

- preserve provider-side prompt caching
- avoid mutating history unnecessarily
- keep memory semantics understandable
- let gateway/ACP/CLI add context without poisoning persistent prompt state

## Related docs

- [Context Compression & Prompt Caching](./context-compression-and-caching.md)
- [Session Storage](./session-storage.md)
- [Gateway Internals](./gateway-internals.md)
