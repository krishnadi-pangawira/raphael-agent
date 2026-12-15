---
name: anti-slop-design-tokens
description: AntiSlopUI palette and layout rules for Android apps.
---

# AntiSlopUI design tokens for Android apps

Always-on palette (specific hex values — no purple, no gradient blobs, no glassmorphism):

- Accent: `#B91C1C` (cinnabar red — Chinese cultural anchor)
- Accent hover: `#991B1B`
- Background: `#0A0A0A` (deep ink)
- Surface: `#F7F3EC` (rice paper)
- Surface soft: `#FFFFFF`
- Text primary: `#111111`
- Text muted: `#57534E`
- Border: `#E7E5E4`
- Border soft: `#D6D3D1`
- Hanzi: `#0A0A0A`
- Pinyin: `#78716C`
- Meaning: `#B91C1C`
- Progress: `#6B8E5E` (moss green)
- Done background: `#F1F7EE`
- Out-of-syllabus: `#EF4444`

Layout rules:
- Left-aligned text, never centered body text.
- No gradient backgrounds or gradient blobs.
- No glassmorphism panels.
- One accent color only; everything else neutral.
- 12dp corner radius on cards.

Typography:
- System sans-serif for UI; serif (Noto Serif CJK / STHeiti / Microsoft YaHei) for Hanzi.
- Hanzi large (52dp+), pinyin smaller (18dp), meaning bold (20dp).

Applied via Android `colors.xml` and `themes.xml` in `app/src/main/res/values/`.

