# Raphael CLI Reference

Live sources when anything looks stale: `raphael --help`, `raphael <command> --help`,
https://hermes-agent.nousresearch.com/docs/reference/cli-commands

### Global Flags

```
raphael [flags] [command]        (no subcommand = interactive chat)

  --version, -V             Show version
  -z, --oneshot PROMPT      One-shot: print ONLY the final response (for scripts/pipes)
  -m MODEL  --provider P    Model/provider override for this invocation
  -t, --toolsets LIST       Comma-separated toolsets for this invocation
  --resume, -r SESSION      Resume session by ID or title
  --continue, -c [NAME]     Resume by name, or most recent session
  --worktree, -w            Isolated git worktree mode (parallel agents)
  --skills, -s SKILL        Preload skills (comma-separate or repeat)
  --profile, -p NAME        Use a named profile
  --yolo                    Skip dangerous command approval
  --tui / --cli             Force the Ink TUI / classic REPL
  --ignore-rules            Skip AGENTS.md/memory/skill injection
  --safe-mode               Disable ALL customizations (troubleshooting)
  --pass-session-id         Include session ID in system prompt
```

### Chat

```
raphael chat [flags]
  -q, --query TEXT          Single query, non-interactive
  --image PATH              Attach a local image to a single query
  -Q, --quiet               Suppress banner, spinner, tool previews
  --checkpoints             Enable filesystem checkpoints (/rollback)
  --max-turns N             Cap tool-calling iterations
  --source TAG              Session source tag (default: cli)
```
(plus the global flags above)

### Configuration

```
raphael setup [section]      Wizard (model|tts|terminal|gateway|tools|agent)
raphael model                Interactive model/provider picker
raphael fallback [add|remove|list]  Fallback provider chain
raphael config [show|edit|get|set|unset|path|env-path|check|migrate]
raphael login / logout       OAuth sign-in / clear stored auth
raphael doctor [--fix]       Check dependencies and config
raphael status [--full]      Component summary (--full: every section)
```

### Tools & Skills

```
raphael tools [list|enable NAME|disable NAME]   Per-platform toolsets (curses UI with no args)

raphael skills list|browse|search QUERY|inspect ID
raphael skills install ID    Hub identifier OR a direct https://…/SKILL.md URL
raphael skills config        Enable/disable skills per platform
raphael skills check|update|uninstall|publish PATH
raphael skills tap add REPO  Add a GitHub repo as a skill source
raphael bundles              Skill bundles (one /<name> alias loads several skills)
```

### MCP Servers

```
raphael mcp add NAME (--url or --command) | remove | list | test NAME
raphael mcp catalog | install NAME     Curated catalog install
raphael mcp configure NAME             Toggle tool selection
raphael mcp-serve                      Run Raphael as an MCP server (mcp-serve plugin)
```
Details (transport, tool discovery, catalog): `references/native-mcp.md`.

### Gateway (Messaging Platforms)

```
raphael gateway run|install|start|stop|restart|status|setup
```

20+ platforms: Telegram, Discord, Slack, WhatsApp (Baileys + Business Cloud API), iMessage (Photon — `raphael photon setup`), Signal, Email, SMS, Matrix, Mattermost, Teams, LINE, SimpleX, ntfy, Google Chat, Home Assistant, DingTalk, Feishu, WeCom, Weixin, API Server, Webhooks. Open WebUI connects via the API Server adapter. Most adapters ship under `plugins/platforms/`.
Docs: https://hermes-agent.nousresearch.com/docs/user-guide/messaging/

### Sessions

```
raphael sessions list|browse|rename ID TITLE|delete ID|export OUT|prune|stats
```

### Cron / Webhooks

```
raphael cron list|create SCHED|edit ID|pause|resume|run ID|remove|status
    Schedules: '30m', 'every 2h', '0 9 * * *', ISO timestamp
raphael webhook subscribe NAME|list|remove NAME|test NAME
```
Webhook payloads/routes: `references/webhooks.md`.

### Profiles

```
raphael profile list|create NAME (--clone|--clone-all|--clone-from)|use|show|delete
raphael profile rename A B | alias NAME | export NAME | import FILE
raphael profile migrate-identity A B   Retry a completed rename's session/routing identity migration
```

### Credentials & Pools

```
raphael auth                 Interactive credential manager
raphael auth add [PROVIDER]  Add OAuth or API-key credential (nous, openai-codex, qwen-oauth, …)
raphael auth list|remove P IDX|reset PROVIDER|status
```
Multiple credentials per provider form a pool that rotates automatically and skips exhausted keys.

### Other

```
raphael desktop / gui        Native desktop app
raphael dashboard            Web admin panel + embedded chat (--stop / --status)
raphael proxy                OpenAI-compatible local proxy backed by an OAuth provider
raphael portal               Quick setup / sign in via Nous Portal
raphael kanban <verb>        Multi-agent work-queue board
raphael project              Named multi-folder workspaces (see references/projects-and-folders.md)
raphael skin list|use|set    Switch/tweak skins (see references/themes.md)
raphael pets <verb>          Pet mascots (see references/petdex.md)
raphael memory setup|status|off|reset   Memory provider
raphael secrets bitwarden|onepassword   External secret stores
raphael moa                  Mixture-of-Agents slots
raphael hooks / security / backup / import / checkpoints / console
raphael logs [-f] [errors]   View agent/error logs
raphael send                 One-off message through a gateway platform
raphael pairing / plugins / insights / journey / computer-use
raphael acp                  ACP server (IDE integration)
raphael completion bash|zsh|fish
raphael update / uninstall
```

Plugin- and provider-supplied subcommands (e.g. `raphael photon setup`) only appear once their plugin is installed/active. Importing from OpenClaw, Claude Code, Codex CLI or Cursor (`raphael import-agent <agent>`, plus the older `raphael claw migrate|cleanup`) comes from the `agent-importers` plugin; a fresh `raphael setup` that finds one of those agents offers to install it.

### Where to Find Things

| Looking for... | Location |
|---|---|
| Config options | `raphael config edit` · [Configuration docs](https://hermes-agent.nousresearch.com/docs/user-guide/configuration) |
| Tools / toolsets | `raphael tools list` · [Tools reference](https://hermes-agent.nousresearch.com/docs/reference/tools-reference) |
| Skills catalog | `raphael skills browse` · [Skills catalog](https://hermes-agent.nousresearch.com/docs/reference/skills-catalog) |
| Provider setup | `raphael model` · [Providers guide](https://hermes-agent.nousresearch.com/docs/integrations/providers) |
| Env variables | `raphael config env-path` · [Env vars reference](https://hermes-agent.nousresearch.com/docs/reference/environment-variables) |
| Gateway logs | `~/.raphael/logs/gateway.log` (or `raphael logs`) |
| Sessions | `raphael sessions browse` (reads state.db) |
