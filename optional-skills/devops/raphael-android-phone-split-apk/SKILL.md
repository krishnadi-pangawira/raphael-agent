---
name: raphael-android-phone-split-apk
description: Use when pulling an installed app APK off Android via ADB.
version: 1.0.0
author: Raphael Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  raphael:
    tags: [adb, android, apk]
    category: devops
---
-

# Pull an installed app's APK (read-only)

Use when copying an installed app's APK from the phone to the computer for analysis. Read-only: no install, uninstall, settings change, or app-data access.

## Split APKs
Modern apps ship as split APKs. `adb shell pm path <pkg>` prints one line per piece — base.apk plus split_config.<abi>.apk and split_config.<dpi>.apk. Pull EVERY line, not just base.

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
