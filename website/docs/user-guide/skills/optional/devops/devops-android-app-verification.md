---
title: "Android App Verification — Use when verifying Android app runtime UI and state"
sidebar_label: "Android App Verification"
description: "Use when verifying Android app runtime UI and state"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Android App Verification

Use when verifying Android app runtime UI and state.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/devops/android-app-verification` |
| Path | `optional-skills/devops/android-app-verification` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `android`, `verification`, `runtime`, `ui`, `testing` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Verify native Android app behavior

Use after an Android app builds, or when a change affects navigation, controls, rendered content, persistence, themes, or release metadata. This skill verifies behavior; pair it with the build skill that produces the APK.

## Always-on rules

- Treat compilation, signing, static parsing, source review, and badging as artifact checks only. They do not prove that a running app or rendered UI works.
- Exercise every changed control and acceptance criterion directly. A visible button that does nothing is a failed criterion.
- If no device or emulator is available, run all executable logic checks and report the exact runtime behavior left unverified. Never convert that limitation into a passing UI result.
- Preserve user data during verification. Use a test install or disposable fixture for destructive flows.

## Procedure

1. **Define the evidence matrix.** Write one row per acceptance criterion: action, expected rendered result, required persistence, and verification method. Mark build-only and runtime-required criteria separately.
2. **Verify the artifact.** Run `apksigner verify --verbose <app.apk>` and `aapt2 dump badging <app.apk>`. Confirm signing schemes, package, root manifest version, label, icon, SDK levels, and launchable activity.
3. **Run Android-free logic checks.** Compile data and test sources with the Kotlin stdlib, then execute them on the JVM:

   ```bash
   kotlinc-jvm -cp <kotlin-stdlib>.jar -d build/test-classes <data-and-test-sources>.kt
   java -cp build/test-classes:<kotlin-stdlib>.jar <TestMainKt>
   ```

   Assert zero, partial, and perfect scoring; boundary indices; persistence transformations; and repeated randomized generation. For quizzes, assert four unique options and exactly one correct answer.
4. **Install and launch.** Use `adb install -r <app.apk>`, then `adb shell am start -n <package>/<launch-activity>`. Confirm the first screen renders and remains open.
5. **Exercise the runtime matrix below.** Test every changed flow, including error and boundary paths. Inspect the actual screen after each action rather than inferring success from a click or log.
6. **Recreate and persist.** Background/reopen or recreate the activity. Confirm theme, progress, and valid item position survive without stale visibility or animation state.
7. **Report evidence.** State what ran, the real outputs, and anything not exercised. Do not declare visual or interaction completion from build evidence alone.

## Runtime test matrix

- **Launch:** initial container renders; no blank screen or immediate crash.
- **Navigation:** every tab builds; back returns to the correct parent; reopening a screen restores valid state.
- **Boundaries:** first and last items work; previous and next remain correct; completed content reopens without an out-of-range index.
- **Reveal interactions:** reveal and hide repeatedly, then advance; the next item shows its front content with no stale rotation or visibility.
- **Completion:** terminal action remains clickable, records completion once, and opens the intended next destination.
- **Quiz or practice:** answer correctly and incorrectly, finish, verify score and persisted progress, then return to the hub.
- **Themes:** inspect text, cards, inputs, dialogs, and controls in both themes; static drawable backgrounds must not remain light in dark mode.
- **Persistence:** recreate the activity and confirm preferences, progress, and the current valid item index survive.

## Framework UI pitfalls

- Give a scrolling/content container above bottom navigation `height = 0` with `weight = 1` inside a vertical `LinearLayout`; `MATCH_PARENT` height consumes the screen and pushes the tab bar off-screen.
- Initialize a tab controller to a sentinel when `switchTab` returns early for the current tab; otherwise the initial tab never builds.
- Clamp restored indices to the valid range before rendering. Completed sessions can persist `index == itemCount`.
- Centralize item navigation. Cancel running animations, restore rotations and visibility, then bind new data; stale view state otherwise survives into later items.
- Keep a terminal button enabled when its action changes to Continue or Next; disabled views do not invoke click listeners.
- For flip cards, animate separate front and back views in two 90-degree phases. Do not rotate one populated container through 180 degrees or negate its `scaleX`; both mirror the content.
- Set `statusBarColor`, `navigationBarColor`, the window background, and light-icon flags when applying a runtime theme; recoloring app views alone leaves a contrasting system bar.
- Preserve the active screen and scroll offset during runtime theme changes; `recreate()` runs startup navigation again and otherwise redirects users to the default tab.
- For bottom navigation, use explicit `weightSum`, equal weighted columns, and full-width centered labels; parent-only gravity can leave unequal outer spacing.
- Use the same view class and fixed height for adjacent action buttons; mixing `Button` and `TextView` leaves inconsistent heights and alignment.
- Theme drawable fills and strokes along with text and root colors. Kotlin color getters alone do not recolor static XML cards and inputs.

## Release checks

- Put `android:versionCode` and `android:versionName` on the root `<manifest>` element and confirm them in badging; attributes on `<application>` are ignored for version reporting.
- Ignore local signing keys and generate development keys locally. Treat a private key committed in any earlier Git revision as exposed even after removing it from the latest tree.
- Attach the exact verified APK to the release and include executable test evidence plus any remaining runtime-verification limit in the report.

## Completion checklist

- [ ] Every criterion has direct evidence.
- [ ] Runtime-required criteria were exercised on a running app or explicitly reported unverified.
- [ ] Boundary, back, completion, and reopen paths passed.
- [ ] Theme and persistence checks passed where applicable.
- [ ] Release APK matches the verified artifact and version metadata.
