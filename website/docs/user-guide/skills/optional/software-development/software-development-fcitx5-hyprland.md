---
title: "Fcitx5 Hyprland — fcitx5 pinyin IME on Hyprland, SUPER+SPACE toggle"
sidebar_label: "Fcitx5 Hyprland"
description: "fcitx5 pinyin IME on Hyprland, SUPER+SPACE toggle"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Fcitx5 Hyprland

fcitx5 pinyin IME on Hyprland, SUPER+SPACE toggle.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/fcitx5-hyprland` |
| Path | `optional-skills/software-development/fcitx5-hyprland` |
| Version | `1.0.0` |
| Author | lw-xiong, Ciel, Contributors, Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `software-development`, `fcitx5-hyprland` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# fcitx5 IME on Hyprland

Give a Hyprland box a Windows-style input-method switch: SUPER+SPACE flips EN ↔ 中文.

## When to Use

- User wants Windows' Win+Space behaviour: one key flips Chinese ↔ English.
- fcitx5 installed but typing stays ASCII, or no candidate window appears.
- Adding/removing an IME or changing its startup default on Hyprland.

## Install

```
printf '%s\n' "$(grep -m1 '^SUDO_PASSWORD=' ~/.raphael/.env | cut -d= -f2-)" | sudo -S pacman -S --needed --noconfirm \
  fcitx5 fcitx5-chinese-addons fcitx5-gtk fcitx5-qt
```

`$SUDO_PASSWORD` is NOT exported into the tool shell — read it from `~/.raphael/.env`, or sudo answers `Sorry, try again`.

## Config (Hyprland lua config: `~/.config/hypr/`)

1. `hyprland/env.lua` — env vars for child apps:
```lua
hl.env("XMODIFIERS", "@im=fcitx")
hl.env("QT_IM_MODULE", "fcitx")
```
2. `hyprland/execs.lua` — inside `hl.on("hyprland.start", ...)`: `hl.exec_cmd("fcitx5 -d --replace")`
3. `variables.lua` — `kbInputMethod = "SUPER + SPACE",`
4. `hyprland/keybinds.lua` — `create_bind(vars.kbInputMethod, hl.dsp.exec_cmd("fcitx5-remote -t"))`

Then `hyprctl reload`; confirm with `hyprctl configerrors` (must be empty) and `hyprctl binds -j`. The bind shows `dispatcher: __lua` with a numeric `arg` — that is normal, not a failure.

`~/.config/fcitx5/profile` must list both IMs with `DefaultIM=keyboard-us` (start in English, not 中文):
```
[Groups/0]
Name=Default
Default Layout=us
DefaultIM=keyboard-us

[Groups/0/Items/0]
Name=keyboard-us

[Groups/0/Items/1]
Name=pinyin

[GroupOrder]
0=Default
```

## Restyle the popup

Default classic UI is white/grey/boxy. Colors alone can't round corners — only a background **image** with alpha can. Theme dir must be named **exactly** as `Theme=`, case included (`themes/amber/` + `Theme=Amber` silently falls back to default).

`~/.local/share/fcitx5/themes/<Name>/theme.conf` + SVGs. Panel SVG is a 9-slice: size the SVG larger than the margin (§) so corners aren't stretched into a capsule.
```ini
[Metadata]
Name=Amber
Version=1
ScaleWithDPI=True

[InputPanel]
NormalColor=#f4e3d1
HighlightColor=#2a1c0a
PageButtonAlignment=Last Candidate

[InputPanel/TextMargin]
Left=8
Right=8
Top=6
Bottom=6

[InputPanel/Background]
Image=panel.svg

[InputPanel/Background/Margin]
Left=9
Right=9
Top=9
Bottom=9

[InputPanel/Highlight]
Image=highlight.svg

[InputPanel/Highlight/Margin]
Left=8
Right=8
Top=8
Bottom=8
```
`panel.svg` = rounded rect `rx=9` with fill + 1px stroke; `highlight.svg` = rounded rect `rx=8`, accent fill. Copy `radio.svg arrow.svg prev.svg next.svg` from `/usr/share/fcitx5/themes/default/` or Menu sections break.

Activate in `~/.config/fcitx5/conf/classicui.conf`:
```ini
Theme=Amber
UseDarkTheme=True
DarkTheme=Amber
Font="Noto Sans CJK SC 11"
MenuFont="Noto Sans CJK SC 11"
VerticalCandidateList=False
```
Match the accent to the Hyprland scheme so the popup doesn't clash: read `~/.config/hypr/scheme/current.lua` (`primary`, `surfaceContainer`, `outlineVariant`, `onSurface`, `onPrimary`).

## Verify without a keyboard

`fcitx5-remote` state: `0` = inactive (no text focus), `1` = active + keyboard-us, `2` = active + pinyin. `fcitx5-remote -n` prints the IM name. A working toggle chain reads `1 → 2 → 1`.

Drive the real key through ydotool (keycode 125 = Super_L, 57 = space):
```
ydotool key 125:1 57:1 57:0 125:0
```
Then `ydotool type "nihao"` into a focused entry and screenshot:
```
grim -o "$(hyprctl monitors -j | python3 -c 'import json,sys;print(json.load(sys.stdin)[0]["name"])')" /tmp/shot.png
```
A candidate bar showing 你好 = working end to end.

## Pitfalls

- **Do not set `GTK_IM_MODULE` / `SDL_IM_MODULE` on Wayland.** Native GTK/Qt apps use `text-input-v3` and work with them unset; the fcitx im module is only for X11/Xwayland apps. Setting them degrades Wayland input. `QT_IM_MODULE=fcitx` is still needed for Qt &lt; 6.7 outside KWin.
- `fcitx5-remote` reports `0` with an empty `-n` until a window takes text focus — not a broken install. Test against a focused entry (zenity `--entry` works), never from a bare shell.
- `hyprctl reload` updates Hyprland's env for apps started afterwards only; an already-running Xwayland app keeps the old environment until restarted.
- `fcitx5 -r --verbose` prints a log then blocks the shell — never run it foreground; redirect and background it.
- `fcitx5-remote -t` with `DefaultIM=pinyin` makes the first press a no-op (already active). Set `DefaultIM=keyboard-us` so press one turns Chinese on, matching Windows.
- **Theme dir name must match `Theme=` byte for byte, including case.** `themes/amber/` with `Theme=Amber` loads nothing and silently falls back to the white default — no error in the log, so it reads as "theme file ignored".
- **`Color=` backgrounds cannot have rounded corners.** fcitx5 classic UI paints a plain rect; only `Image=` (SVG/PNG with alpha) rounds. A `Color=`+`BorderColor=` theme stays boxy no matter what radius you want.
- **9-slice stretching:** the panel SVG is stretched around `Background/Margin` (the corner inset). SVG smaller than the margin, or margin near half the SVG, turns corners into capsule arcs. Keep the SVG 48px and the margin ≤10.
- **Screenshots: capture the focused monitor.** `grim -o` with the first monitor grabs the wrong output on a multi-monitor box — filter `hyprctl monitors -j` on `focused`. Find the popup by pixel (search the theme background hex) instead of eyeballing it.
- **Xwayland apps (zenity) don't get `text-input-v3`** — candidates work but the popup can sit away from the cursor. Test in a native Wayland app (kitty) for the real look.
- Don't `setsid`/`nohup` fcitx5 from a Hermes shell — the wrapper is rejected. Use `terminal(background=true)` or Hyprland's own `exec_cmd`.
