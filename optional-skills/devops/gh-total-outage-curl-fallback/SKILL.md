---
name: gh-total-outage-curl-fallback
description: Use when every gh call EOFs, REST included.
version: 1.0.0
author: Raphael
license: MIT
platforms: [linux, macos, windows]
metadata:
  raphael:
    tags: [gh, github, api, curl, fallback]
    category: devops
---
-

# gh total outage: fall back to curl with `gh auth token`

## When to Use

Every `gh` call — not just the GraphQL-backed ones — answers
`Post "https://api.github.com/graphql": EOF`,
`Get "https://api.github.com/repos/O/R/pulls/N": EOF`, or the same for
`gh issue list`. The github skill's retry-3-5-times rule fails here: the
fault is gh's HTTP stack, not a transient GraphQL hiccup. Diagnose in one
call (`curl -sS -o /dev/null -w '%{http_code}' https://api.github.com/rate_limit`):
a 200 while gh EOFs means the API is healthy and gh is not.

## Rule

Drop to curl immediately with `$(gh auth token)` — keep using gh for git
remote names and auth only. Wrap each call in a small retry loop (3-6
attempts, 3-4s sleep) and parse JSON with python. A 422 body, a `{}` with
`message`, or empty stdout all mean "retry"; never read a single failure as
the answer.

Issue listings, PR state, check runs and comments all work through
`https://api.github.com/repos/<owner>/<repo>/...`. PR creation is
`-X POST ... /pulls` with `head` owner-qualified (`lw-xiong:branch`).

## Why python, not bash loops

python keeps the retry logic readable: shell + curl + grep turns a
five-call status check into quoting soup. The token prints masked by
default, but never echo it into a transcript.
