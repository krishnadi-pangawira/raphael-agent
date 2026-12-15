---
name: hunt-xss
description: Use when hunting xss on any target.
version: 1.0.0
author: Raphael
license: MIT
platforms: [linux, macos, windows]
metadata:
  raphael:
    tags: [bug-bounty, hunt-xss]
    category: security
---
-

## Autonomous Testing Priority

**Verify reflection before claiming XSS — encoding is everything.**

Your payload must appear in the response body with angle brackets UNESCAPED. `<script>` is XSS. `&lt;script&gt;` is safe encoding — not vulnerable.

**Use a UNIQUE NUMERIC CANARY in your proof payload** — e.g. `<script>alert(91234)</script>` or `"><img src=x onerror=alert(91234)>`. Pick a distinct...

This skill exceeds 14000 characters and is split into reference parts. Each part is a standalone section of the original procedure.

## Parts
  - references/part-01.md
  - references/part-02.md
  - references/part-03.md
