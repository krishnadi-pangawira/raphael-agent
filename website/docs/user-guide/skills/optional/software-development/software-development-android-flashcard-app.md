---
title: "Android Flashcard App — Build Kotlin Android flashcard apps without Gradle"
sidebar_label: "Android Flashcard App"
description: "Build Kotlin Android flashcard apps without Gradle"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Android Flashcard App

Build Kotlin Android flashcard apps without Gradle.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/android-flashcard-app` |
| Path | `optional-skills/software-development/android-flashcard-app` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux |
| Tags | `android`, `kotlin`, `flashcard`, `language-learning`, `hsk` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Build and extend Kotlin Android flashcard / language-learning apps (no Gradle)

## When to Use

Use when developing or modifying the WenShu Kotlin Android language-learning app (or a similar flashcard app): HSK lesson content, flashcard screens with tap-to-reveal card flips, lesson completion tracking, progress bars, practice modes, and the no-Gradle build pipeline.

## Always-on rules

- Build a real signed APK, verify it with `apksigner` (v1/v2/v3), and install-test on the device before reporting completion.
- Follow the project's commit message style: `type:scope: short description` (e.g., `fix:lesson: ...`, `data:hs3: ...`), matching the silica project convention.
- Tag releases (`v1.3.2`) and create GitHub releases via `gh release create` with `--notes-file` and the APK attached.
- Preserve working learning functionality and data — never introduce fake progress, fake vocabulary, or fabricated lesson completion.
- Do not create buttons that look functional but do nothing.

## Procedure

### 1. Lesson data model

Store lessons in `HskData.kt` as `HskLesson(id, title, sub, words: List<HskWord>)` grouped into `HskModule(level, title, subtitle, lessons)`. Each `HskWord` has `hanzi`, `pinyin`, `meaning`, `pos`, and optional `outOfSyllabus`. Import real textbook vocabulary (hanzi + pinyin + part of speech + meaning) — never fabricate words.

### 2. HSK level gating

Gate unreleased levels behind `level > N` in BOTH places:
- Module card `setOnClickListener` (wrap in `if (mod.level > N) { show "Coming soon" } else { setOnClickListener ... }`).
- Learn tab content (wrap the lesson list in `if (selectedLevel > N) { show "Coming soon" } else { render lessons }`).
Keep `N` at the highest released level (e.g., `level > 3` releases HSK 1–3, holds 4–5).

### 3. Flashcard screen (tap-to-reveal)

- Show hanzi + pinyin on front, meaning on back.
- Animate with `rotationY` 0→90→content swap→90→180 (continuous two-phase flip). Avoid 90→270→360 jumps (mirrored/glitchy).
- Wrap `Typeface.createFromAsset()` in try-catch with system typeface fallback — missing/malformed fonts crash the Activity.
- Bundle `app/src/main/assets/` into the APK zip during packaging (the no-Gradle build script only adds `classes.dex` by default).

### 4. Per-lesson progress tracking

- Track reviewed words per lesson as a JSON set of word indices under `completed:<lesson.id>` in SharedPreferences.
- A word counts as reviewed when its meaning is revealed (card flipped).
- Progress bar percentage = `completed.size * 100 / totalWords`, not cursor position.
- Auto-mark a lesson `done:<lesson.id> = true` when `completed.size >= totalWords`.
- On lesson card, render a progress bar tracing completion; show "Completed" / "Available" state.

### 5. Navigation and restart

- Previous/Next buttons stacked vertically with 10dp spacer; Previous disabled at index 0.
- At the last word, Next becomes "Next lesson" and opens the following lesson (or shows "All lessons complete" and returns to Learn tab).
- When a lesson is done, Next becomes "Restart lesson" — clicking it clears `done:<lesson.id>`, `completed:<lesson.id>`, and `card_progress:<lesson.id>`, then rebuilds the lesson screen.
- Shuffle button shuffles `lesson.words` in place and jumps to index 0.

### 6. Practice variety (anti-repetition)

- Keep a 200-question recency queue (JSON array under `recent_question_queue`) and pass it as `exclude` to `PracticeData.generate()` so sessions never repeat recent question variations.
- `HskLesson.words` must be `var` (not `val`) to allow shuffling.

### 7. Daily retention loop (streak + XP goal + combo)

- Put date/streak/goal/combo math in a pure `Streak.kt` object (no Android deps), like `Srs.kt`, so it is JVM-testable. `build.sh` compiles `*.kt` by wildcard, so a new file is auto-included; the JVM test command lists files explicitly — add the new file there too.
- `dayIndex = Math.floorDiv(epochMs + tzOffsetMs, DAY_MS)` for local-day boundaries. `advance(lastDay, today, streak)` returns streak on the same day, streak+1 on a consecutive day, else 1. `liveStreak` shows the count only if active today or yesterday, else 0.
- One `recordDailyActivity(xp)` helper banks `xp_total`, advances `streak_count`/`streak_last_day`, and tracks `streak_best` plus `xp_today`/`xp_today_day`. Call it from EVERY activity (lesson, SRS review finish, practice results) — XP must not flow only through quizzes, or lesson-only users never build a streak.
- Lesson completion has two entry points (auto-reveal at the last word, and last-word Next). Guard the award with `wasDone = prefs.getBoolean("done:<id>", false)` so XP/streak fire once per lesson.
- Combo: track the best consecutive-correct run in the quiz; `comboBonus = ((maxCombo/5)*5).coerceIn(0,20)`; add it to session XP and show it on the results screen.
- Add `bestStreak: Int = 0` to `PlayerStats` (defaulted so existing callers/tests stay valid) and gate streak achievements on it.

## Pitfalls

- Cursor-based progress (`currentIdx`) does NOT reflect completion — a user can flip back and forth without reviewing new words. Track reviewed word indices separately.
- Placing `versionCode`/`versionName` on `<application>` instead of `<manifest>` leaves `aapt2 dump badging` reporting empty values — put them on the root `<manifest>` element.
- With `set -euo pipefail`, `aapt2 dump badging ... | head -14` triggers SIGPIPE (exit 141); use `| sed -n '1,14p'` instead.
- `d8` rejects directories — pass individual `.class` files via `$(find ... -name '*.class')`.
- `android:padding` does not accept two values like "8dp 16dp" — use `paddingHorizontal`/`paddingVertical`.
- `AppCompatActivity` requires androidx (unavailable without Gradle) — use `android.app.Activity` and framework-only views.
- `LinearLayout.addView(view, weightFloat)` is invalid — use `LayoutParams(0, WRAP_CONTENT)` with `weight = 1f`.
- `tests/source_check.py` uses bare `assert ... in text` with vars `text`/`practice`/`srs`/`root` (not a `check()` helper) — read the real file before patching; a stale read can show a different form.
- The terminal backend here is bash, not fish: `$status`/`$pipestatus[1]` print empty/`[1]`; use `sh -c '...; echo $?'` for real exit codes.
- `skill_manage` operations schema may expose only `action: create`; to patch an existing skill, edit its `SKILL.md` with the file `patch` tool instead of retrying `create`.

## references/

- None yet.
