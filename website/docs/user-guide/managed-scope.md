---
sidebar_position: 3
title: "Managed Scope"
description: "Administrator-pinned, user-immutable config and secrets via a system-level managed directory"
---

# Managed Scope

**Managed scope** lets an administrator push a baseline of configuration and
secrets that a standard (non-root) user **cannot override**. It is intended for
fleet/org deployments where IT needs to pin, for example, the model provider, a
shared API base URL, or `security.redact_secrets: true` across every user on a
machine.

When a managed scope is present, the values it specifies win over the user's
`~/.raphael/config.yaml`, `~/.raphael/.env`, and even the shell environment — for
exactly the keys it pins. Everything else stays fully user-controlled.

:::note Different from a package-manager–locked install
A package-manager–managed install (declarative-distro / formula) blocks *all*
config mutation and tells you to use your package manager. Managed scope is a
separate mechanism: it injects *specific immutable values* on a per-key basis
rather than locking the whole config. The two are independent and can coexist.
:::

## Where it lives

Managed scope is read from a system-level directory, default `/etc/raphael`:

```text
/etc/raphael/
├── config.yaml     # managed config layer (wins over ~/.raphael/config.yaml)
└── .env            # managed env layer (wins over ~/.raphael/.env + shell)
```

The directory and files are owned by `root` (directory mode `0755`, files
`0644`): readable by everyone, writable only by an administrator. **That
filesystem permission is the enforcement mechanism** — a standard user can read
the managed files but cannot edit them.

Either file is optional. A missing managed directory or missing file simply
means "no managed scope," and configuration resolves exactly as it does without
the feature.

### Relocating the directory

The location can be relocated with the `RAPHAEL_MANAGED_DIR` environment variable
(for containers or non-`/etc` deployments). This is a deployment/bootstrap path
knob — like `RAPHAEL_HOME` — set by the same administrator who owns the managed
files. Raphael ignores the variable (in any letter case) in every `.env`, secret
source and top-level `config.yaml` key, and logs a warning when it skips one: set
it in the launch environment (service unit `Environment=`, container image), not
in `~/.raphael/.env`. On NixOS, `services.raphael-agent.environment` is written to
`$RAPHAEL_HOME/.env`, so it can't carry this variable: use
`systemd.services.raphael-agent.environment` (and
`systemd.services.raphael-backend.environment` when the backend runs),
`environment.variables` for interactive shells, or, in container mode, an `--env`
entry in `services.raphael-agent.container.extraOptions` with the directory mounted
through `container.extraVolumes`. The Home Manager module writes
`services.raphael-agent.environment` to the same `.env`: set the variable on the
user units instead, with `systemd.user.services.raphael-agent.Service.Environment`
(and `raphael-backend`) on Linux, or
`launchd.agents.raphael-agent.config.EnvironmentVariables` (and `raphael-backend`)
on macOS.

```bash
# Point managed scope at a custom directory (set by IT / the deployment, not the user)
export RAPHAEL_MANAGED_DIR=/opt/org/raphael-policy
```

:::warning
A user who can set `RAPHAEL_MANAGED_DIR` can repoint managed scope at a directory
they control, defeating it. In a real deployment this variable should be fixed
by the administrator (e.g. baked into the service unit / container image), not
left user-settable. `raphael doctor` reports the *resolved* managed directory so
a redirect is visible.
:::

## Precedence

For the keys a managed layer specifies, the order is (highest wins):

| Tier | config.yaml | .env |
|---|---|---|
| 1 | `/etc/raphael/config.yaml` (managed) | `/etc/raphael/.env` (managed) |
| 2 | `~/.raphael/config.yaml` (user) | `~/.raphael/.env` (user) |
| 3 | built-in defaults | pre-existing shell environment |

Merging is **leaf-level**: pinning `model.default` does not freeze the rest of
`model.*`. A managed `config.yaml` of:

```yaml
model:
  default: org/standard-model
```

forces `model.default` for every user while leaving `model.fallback` (and every
other key) under user control.

:::note Precedence note
For the keys it pins, managed scope deliberately wins over the shell environment
too — otherwise it would not be "managed." This is the one place that inverts the
usual "an environment variable overrides config.yaml" rule, and it applies only
to the specific keys the managed layer specifies.
:::

When the managed `config.yaml` pins a non-empty `terminal.backend`, a profile
`.env` or `.op.env` that exists but cannot be read (a sandbox launcher withholds
them and passes the keys as environment) loads as absent with a warning; without
that pin the read error still stops Raphael.

## Seeing what's managed

```bash
raphael config        # shows a header naming the managed source + the pinned keys
raphael doctor        # reports the resolved managed dir + pinned key counts
```

If you try to change a managed value, Raphael refuses and names the source:

```bash
$ raphael config set model.default my/model
Cannot set 'model.default': it is managed by your administrator
(/etc/raphael/config.yaml) and cannot be changed.
```

The same applies to managed secrets — `raphael config set` / setup will not write
a user value for an env key pinned by the managed `.env`.

## Setting up a managed scope (administrators)

```bash
sudo mkdir -p /etc/raphael

# Pin some config values for every user on this machine
sudo tee /etc/raphael/config.yaml >/dev/null <<'YAML'
model:
  provider: nous
security:
  redact_secrets: true
YAML

# Optionally pin a shared, non-sensitive env value
sudo tee /etc/raphael/.env >/dev/null <<'ENV'
OPENAI_API_BASE=https://inference.example.com/v1
ENV

sudo chmod 0755 /etc/raphael
sudo chmod 0644 /etc/raphael/config.yaml /etc/raphael/.env
```

Changes take effect on the next Raphael start (a malformed managed file is logged
loudly and ignored — it never blocks startup, but the admin should check
`raphael doctor` to confirm the policy is being applied).

## Security model and limitations (v1)

- **Enforcement is filesystem permissions only.** If a user has write access to
  the managed directory (or runs Raphael as `root`), managed scope is advisory.
- **The managed `.env` is world-readable** (`0644`), so any local user can read
  secrets pushed through it. Use it for shared, non-sensitive values (an org API
  base URL, feature defaults) rather than high-sensitivity secrets.
- **The agent's own tools are not hard-blocked from a managed *env* value.** A
  managed environment variable is applied at startup, but nothing stops the
  agent from setting a different value inside its own subprocess shell. v1 is a
  management-convenience boundary against a normal user, not an un-escapable
  sandbox.

The following are intentionally **out of scope for v1** and may come later:

- A hard boundary that the agent itself cannot escape.
- Native managed locations on macOS and Windows (v1 is Linux/POSIX-first).
- Drop-in fragment directories (`managed.d/`) for layered policy.
- Signed / integrity-checked managed files.
- Remote / device-management (MDM) delivery.
- Tighter (group-scoped) permissions for managed secrets.
