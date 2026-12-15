---
title: "Android Apk Build — Build signed Android APKs from Kotlin source no Gradle"
sidebar_label: "Android Apk Build"
description: "Build signed Android APKs from Kotlin source no Gradle"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Android Apk Build

Build signed Android APKs from Kotlin source no Gradle.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/android-apk-build` |
| Path | `optional-skills/software-development/android-apk-build` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `android`, `apk`, `kotlin`, `build`, `verify` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Build a signed Android APK from Kotlin source (no Gradle, no Android Studio)

## When to Use

Use when the user wants a real signed Android APK built from Kotlin/Java source without Gradle or Android Studio — e.g., a flashcard app, language tool, or small utility that installs on a device.

## Always-on rules

- Verify everything yourself before reporting back — run every build step, check exit codes, inspect output, sign and verify the APK with apksigner. Never report success from an unverified artifact.
- Build a real signed APK, not a PWA or HTML stub, when the user asks for an app.
- Apply AntiSlopUI: no purple, no gradient blobs, no glassmorphism, no centered-everything. Cinnabar red accent (#B91C1C), deep ink (#0A0A0A) + rice paper (#F7F3EC) neutrals, left-aligned text, specific hex tokens throughout.

## Procedure

1. **Scaffold the tree.** Create `app/src/main/AndroidManifest.xml`, `app/src/main/kotlin/<pkg>/`, and `app/src/main/res/{layout,values,drawable,mipmap-mdpi,mipmap-hdpi,mipmap-xhdpi,mipmap-xxhdpi,mipmap-xxxhdpi}/`.
2. **Write the manifest.** Declare `package`, `uses-sdk` with `android:minSdkVersion` and `android:targetSdkVersion` (modern phones reject APKs without them as "not compatible"), launcher icon (`@mipmap/ic_launcher`), activities with `android:exported`, `screenOrientation="portrait"`, and an intent-filter with MAIN + LAUNCHER on the entry activity.
3. **Write resources.** `colors.xml`, `strings.xml`, `themes.xml`, layout XMLs, drawables. XML header must be `encoding="utf-8"`.
4. **Install app icons.** Copy the icon PNG into each `mipmap-*/ic_launcher.png` and `ic_launcher_round.png` at 48/72/96/144/192 px respectively.
5. **Compile resources.** `aapt2 compile -o build/compiled/ <file>` for **each resource file individually** — aapt2 rejects directories.
6. **Link resources.** `aapt2 link -o build/app_linked.apk -I <sdk>/platforms/android-33/android.jar --manifest app/src/main/AndroidManifest.xml --java build/R_gen/ $(find build/compiled -type f)` — pass individual compiled files, not directories.
7. **Compile R.java.** `javac -source 8 -target 8 -cp android.jar -d build/classes_java build/R_gen/com/<pkg>/R.java`.
8. **Compile Kotlin.** `kotlinc-jvm -cp android.jar:build/classes_java:<kotlin-stdlib>.jar -d build/classes_kotlin app/src/main/kotlin/**/*.kt` — include the Kotlin stdlib jar on the classpath.
9. **Convert to DEX.** `d8 --release --lib android.jar --output build/dex/ <all .class files> <kotlin-stdlib>.jar` — bundle the Kotlin stdlib jar into d8 input, or the app crashes instantly on open with `NoClassDefFoundError` for every Kotlin class (data classes, `listOf`, `object`). Pass individual `.class` files, d8 rejects directories.
10. **Package.** Copy `app_linked.apk` to `app_unsigned.apk`, then add `build/dex/classes.dex` and every file under `app/src/main/assets/` into the zip — assets are not bundled automatically, and `Typeface.createFromAsset` or raw asset reads throw `FileNotFoundException` at runtime if they are missing from the APK.
11. **Sign.** `keytool -genkeypair ...` to create a keystore, then `apksigner sign --ks ... --out build/app.apk build/app_unsigned.apk`.
12. **Verify.** `apksigner verify --verbose build/app.apk` must print `Verifies` for v1/v2/v3 schemes. `aapt2 dump badging build/app.apk` confirms package name, label, icon, and launchable activity.

## Pitfalls

- `aapt2 compile` rejects directories — pass individual resource files only, or linking fails with "failed to read magic from input: Is a directory."
- `aapt2 link` rejects directories — pass individual compiled files via `$(find ... -type f)`.
- `android:padding` does not accept two values like "8dp 16dp" — use `android:paddingHorizontal` and `android:paddingVertical`.
- XML encoding attribute must be `utf-8`; values like `drawable` cause "unknown encoding."
- `Rotate3dAnimation` is not in the Android SDK — write a custom `Animation` subclass using `Camera` for 3D card flips.
- `AppCompatActivity` requires androidx (unavailable without Gradle) — use `android.app.Activity` and framework-only views.
- `d8` rejects directories as input — pass individual `.class` files or compilation fails with "Unsupported source file type."
- Never ship an unsigned APK — `apksigner verify` must pass before reporting completion.
- Missing `uses-sdk` (`minSdkVersion`/`targetSdkVersion`) makes modern phones reject the APK as "not compatible" — add `android:minSdkVersion="21"` and `android:targetSdkVersion="34"` to the manifest.
- Put `android:versionCode` and `android:versionName` on the root `<manifest>` element; placing them on `<application>` leaves `aapt2 dump badging` reporting `versionCode='' versionName=''`.
- With `set -euo pipefail`, replace `aapt2 dump badging ... | head -14` with `| sed -n '1,14p'`; `head` closes the pipe early and terminates the build with exit 141 (SIGPIPE).
- Kotlin stdlib not bundled in d8 input causes instant crash on open — every Kotlin class (data classes, `listOf`, `object HskData`) throws `NoClassDefFoundError`. Add `<kotlin-stdlib>.jar` to both kotlinc `-cp` and d8 input.
- Kotlin `max()` is unresolved without import — use `kotlin.math.max()`.
- `LinearLayout.addView(view, weightFloat)` is invalid — use `LayoutParams(0, WRAP_CONTENT)` with `weight = 1f` instead.
- Assets under `app/src/main/assets/` are not copied into the APK by the package step — add them to the zip explicitly, or `Typeface.createFromAsset` and raw asset reads throw `FileNotFoundException` at runtime.
- Wrap `Typeface.createFromAsset()` in a try-catch with a system typeface fallback — font files can be missing or malformed on some devices, and an uncaught `RuntimeException` crashes the whole Activity (e.g., the profile screen crashing on tap).

## references/

- `references/anti-slop-design-tokens.md` — reusable palette and AntiSlopUI rules applied to this app class.
