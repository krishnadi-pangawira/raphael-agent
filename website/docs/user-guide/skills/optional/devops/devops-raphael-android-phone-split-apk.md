---
title: "Raphael Android Phone Split Apk — Use when pulling an installed app APK off Android via ADB"
sidebar_label: "Raphael Android Phone Split Apk"
description: "Use when pulling an installed app APK off Android via ADB"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Raphael Android Phone Split Apk

Use when pulling an installed app APK off Android via ADB.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/devops/raphael-android-phone-split-apk` |
| Path | `optional-skills/devops/raphael-android-phone-split-apk` |
| Version | `1.0.0` |
| Author | Raphael Agent |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `adb`, `android`, `apk` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Pull an installed app's APK (read-only)

Use when copying an installed app's APK from the phone to the computer for analysis. Read-only: no install, uninstall, settings change, or app-data access.

## Split APKs
Modern apps ship as split APKs. `adb shell pm path <pkg>` prints one line per piece — base.apk plus split_config.&lt;abi>.apk and split_config.&lt;dpi>.apk. Pull EVERY line, not just base.

```sh
adb shell pm path com.duolingo
# package:/data/app/~~.../com.duolingo-.../base.apk
# package:/data/app/~~.../com.duolingo-.../split_config.arm64_v8a.apk
# package:/data/app/~~.../com.duolingo-.../split_config.xxhdpi.apk
adb pull /data/app/~~.../base.apk ./base.apk
```

## Facts
- APKs under /data/app are world-readable; `adb pull` needs no root. App-private data under /data/data does need root (see raphael-android-phone).
- USB pull is fast (~35 MB/s); a 165 MB base.apk transfers in ~5 s.
- Get version with `adb shell dumpsys package <pkg> | grep versionName`.
- Verify the pulled APK starts with `PK` before analysis.
