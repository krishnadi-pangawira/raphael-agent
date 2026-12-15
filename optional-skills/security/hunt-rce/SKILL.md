---
name: hunt-rce
description: Use when hunting rce on any target.
version: 1.0.0
author: Raphael
license: MIT
platforms: [linux, macos, windows]
metadata:
  raphael:
    tags: [bug-bounty, hunt-rce]
    category: security
---
-

## Autonomous Testing Priority

**Content-type is the #1 silent failure mode for command injection.**

Traditional web forms use `Content-Type: application/x-www-form-urlencoded`. If you send a JSON body (`{"host":"127.0.0.1;id"}`) to a form endpoint, the server reads `request.form['host']` and gets nothing — the app executes normally with no injection, returning a plausible 200 response. You get...

This skill exceeds 14000 characters and is split into reference parts. Each part is a standalone section of the original procedure.

## Parts
  - references/part-01.md
  - references/part-02.md
  - references/part-03.md
