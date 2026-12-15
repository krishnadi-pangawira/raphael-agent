---
title: "Systemd Services — Create and manage systemd services and timers, with"
sidebar_label: "Systemd Services"
description: "Create and manage systemd services and timers, with"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Systemd Services

Create and manage systemd services and timers, with.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/devops/systemd-services` |
| Path | `optional-skills/devops/systemd-services` |
| Version | `1.0.0` |
| Author | Raphael (adapted from sickn33/agentic-awesome-skills) |
| License | MIT |
| Platforms | linux |
| Tags | `systemd`, `services`, `timers`, `user-units`, `journalctl`, `kokoro-daemon` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Systemd services and timers

Create, manage, and monitor systemd units. Prefer user units (`systemctl --user`) for Raphael-owned daemons (e.g. kokoro-daemon); use system units only via non-interactive sudo (`printf '%s\n' "$SUDO_PASSWORD" | sudo -S <cmd>`).

## When to Use

- Running a Raphael-owned process as a managed background service (kokoro-daemon, TTS socket client)
- Replacing cron with systemd timers (better logging, dependency control, `Persistent=true` for missed runs)
- Socket activation for on-demand startup
- Resource limits (CPU/memory/I/O) and restart policy on a service
- Debugging service startup failures via `journalctl`

## Where unit files live

- System units: `/etc/systemd/system/` — needs root (non-interactive sudo path above)
- User units: `~/.config/systemd/user/` — no root needed; persists across reboot only with `loginctl enable-linger $USER`

## User unit example — kokoro-daemon (TTS)

```ini
# ~/.config/systemd/user/kokoro-daemon.service
[Unit]
Description=Raphael kokoro TTS daemon (Unix socket)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
ExecStart=~/.raphael/bin/kokoro-daemon
Restart=on-failure
RestartSec=5
# Runtime venv is a symlink to the committed pm generation; restart after `raphael pm install --extra`
Environment=PYTHONUNBUFFERED=1
StandardOutput=journal
StandardError=journal
SyslogIdentifier=kokoro-daemon

[Install]
WantedBy=default.target
```

## Commands

```bash
# Reload after creating or editing any unit file
systemctl --user daemon-reload

# Start / stop / restart a user service
systemctl --user start kokoro-daemon
systemctl --user stop kokoro-daemon
systemctl --user restart kokoro-daemon

# Enable at login (lingering must be enabled for boot-time start)
systemctl --user enable kokoro-daemon
systemctl --user enable --now kokoro-daemon

# Status and health
systemctl --user status kokoro-daemon
systemctl --user is-active kokoro-daemon
systemctl --user is-failed kokoro-daemon
systemctl --user reset-failed kokoro-daemon

# System unit (root, non-interactive sudo)
printf '%s\n' "$SUDO_PASSWORD" | sudo -S systemctl daemon-reload
printf '%s\n' "$SUDO_PASSWORD" | sudo -S systemctl status <unit>

# Logs
journalctl --user -u kokoro-daemon -n 100        # last 100 lines
journalctl --user -u kokoro-daemon -f            # follow

# Verify unit files before enabling
systemd-analyze verify ~/.config/systemd/user/*.service
```

## Timer units (cron replacement)

```ini
# ~/.config/systemd/user/backup.timer
[Unit]
Description=Daily backup timer

[Timer]
OnCalendar=*-*-* 02:30:00
Persistent=true
RandomizedDelaySec=900
Unit=backup.service

[Install]
WantedBy=timers.target
```

```bash
systemd-analyze calendar "Mon..Fri *-*-* 09:00"
systemctl --user list-timers --all
systemctl --user enable --now backup.timer
systemctl --user start backup.service   # run immediately for testing
```

## Socket activation

```ini
# ~/.config/systemd/user/kokoro.socket
[Unit]
Description=kokoro-daemon activation socket

[Socket]
ListenStream=%t/kokoro-daemon.sock
Accept=no

[Install]
WantedBy=sockets.target
```

```bash
systemctl --user enable --now kokoro.socket
systemctl --user list-sockets
```

## Rules and pitfalls

- **User units need lingering for boot-time starts:** `loginctl enable-linger $USER` (check with `loginctl show-user $USER -o json | grep Linger`).
- **`Type=notify`/`WatchdogSec`** require the application to speak sd_notify; otherwise use `Type=simple` and omit the watchdog.
- **Socket activation** requires the app to accept the inherited socket fd.
- **Root is non-interactive on this host:** always pipe `$SUDO_PASSWORD` into `sudo -S`; never assume a password prompt will work.
- **Never place Raphael-owned units under a repo tree** (skills/, plugins/, runtime/) — updates overwrite them. User-local tree (`~/.raphael`, `~/.config/systemd/user`) only.
- Validate with `systemd-analyze verify`; inspect failures with `journalctl --user -u <unit> -b` and `systemctl --user show <unit> -p MainPID,MemoryCurrent,CPUUsageNSec`.
- **`pgrep -f`/`pkill -f` self-match:** the pattern text appears in your own `bash -c` wrapper's cmdline, so `pgrep -f bridge.mjs | head -1` can return your own shell (its env, not the target's). Filter with `grep -v "bash -c"` or match the exact binary path; verify PID identity via `/proc/<pid>/cmdline` before reading its environment.

## Raphael HUD units (raphael-hud, raphael-hud-runner)

- `raphael-hud.service` runs `runner/service-supervisor.mjs` (manages bridge 3219 + Hugo 3217, lock port 3221); `raphael-hud-runner.service` runs `runner/runner.mjs` (queue executor, heartbeat `system/v2/runner-status.json`).
- The supervisor writes `.runtime/services-paused.json` on SIGTERM and then refuses to boot (`"stop","reason":"pause_marker"`, exit 0 after ~90 ms). Delete the file before restarting.
- Desktop-session env (HYPRLAND_INSTANCE_SIGNATURE, WAYLAND_DISPLAY) reaches user units only through the systemd user manager. Verify with `systemctl --user show-environment`; re-import after Hyprland restarts via `dbus-update-activation-environment`. A supervisor started from a stale shell loses these for every child it respawns — hyprctl then fails with "HYPRLAND_INSTANCE_SIGNATURE not set".

## Power management (Lenovo Legion, ideapad_laptop)
- Cap charging without TLP: `f=$(ls -d /sys/bus/platform/drivers/ideapad_acpi/*/conservation_mode)` then `sudo sh -c "echo 1 > $f"`. Read back the same path: 1 = conservation on (charger stops near 60%), 0 = off. The kernel exposes no `charge_control_*` threshold knobs on ideapad_laptop, so TLP adds nothing here.
- Conservation mode never discharges: a battery already at 100% stays at 100% until load drains it below the cap.
- Agent-initiated poweroff is hard-blocked by the harness governance layer: `shutdown -h` and `systemctl poweroff` both return "BLOCKED (hardline): system shutdown/reboot". Hand the user the command to run in their own terminal; do not route around the block with systemd-run or a timer unit.
