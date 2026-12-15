---
title: "Web App Security — Web application security checks: headers, CSP, CSRF"
sidebar_label: "Web App Security"
description: "Web application security checks: headers, CSP, CSRF"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Web App Security

Web application security checks: headers, CSP, CSRF.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/security/web-app-security` |
| Path | `optional-skills/security/web-app-security` |
| Version | `1.0.0` |
| Author | Raphael (adapted from mukul975/anthropic-cybersecurity-skills) |
| License | Apache-2.0 |
| Platforms | linux, macos, windows |
| Tags | `web-security`, `xss`, `csp`, `csrf`, `cookies`, `sql-injection`, `cors`, `headers`, `secret-scanning`, `owasp`, `hardening`, `audit` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# Web Application Security

Web security checks drawn from the [anthropic-cybersecurity-skills](https://github.com/mukul975/anthropic-cybersecurity-skills) library (818 skills, Apache-2.0), filtered to what matters for small web apps like KERN: HTTP security headers, CSP, CSRF, cookie security, SQL injection, XSS, CORS, and secret scanning.

**Authorization rule:** Only run these against applications you own or have written permission to test. Unauthorized testing is illegal.

## 1. Security Headers Audit

Check every page for missing or weak browser-level protections:

```bash
# Collect all security headers
curl -s -I "https://target.example.com/" | grep -iE \
  "(strict-transport|content-security|x-frame|x-content-type|x-xss|referrer-policy|permissions-policy|set-cookie|server|x-powered-by|cache-control)"

# Check across multiple pages
for page in "/" "/login" "/api/health" "/admin" "/account/settings"; do
  echo "=== $page ==="
  curl -s -I "https://target.example.com$page" 2>/dev/null | grep -iE \
    "(strict-transport|content-security|x-frame|x-content-type|referrer-policy|set-cookie|server|x-powered)"
  echo
done
```

**What good looks like:**
| Header | Recommended value |
|---|---|
| `Strict-Transport-Security` | `max-age=31536000; includeSubDomains; preload` |
| `Content-Security-Policy` | `default-src 'self'; script-src 'self' 'nonce-{random}'` (no `unsafe-inline`, no `unsafe-eval`) |
| `X-Frame-Options` | `DENY` or `SAMEORIGIN` |
| `X-Content-Type-Options` | `nosniff` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` or `no-referrer` |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` (restrict unused) |
| `Server` / `X-Powered-By` | removed or generic (no version info) |

**Cookie security:** every `Set-Cookie` must have `Secure`, `HttpOnly`, and `SameSite=Strict|Lax`. Session cookies especially.

## 2. Content Security Policy (CSP)

Extract and audit the CSP header:

```bash
CSP=$(curl -s -I "https://target.example.com/" | grep -i "content-security-policy" | cut -d: -f2-)
echo "$CSP"
echo "$CSP" | tr ';' '\n' | while read directive; do
  echo "$directive" | grep -q "unsafe-inline" && echo "  WARNING: unsafe-inline (XSS risk)"
  echo "$directive" | grep -q "unsafe-eval" && echo "  WARNING: unsafe-eval (XSS risk)"
  echo "$directive" | grep -q " \* " && echo "  WARNING: wildcard origin"
done
```

Red flags: `unsafe-inline` in `script-src`, `unsafe-eval`, wildcard `*` in any directive, `data:` in `script-src`, missing `default-src`, `Content-Security-Policy-Report-Only` (not enforcing).

## 3. CSRF Testing

For every state-changing endpoint (POST/PUT/DELETE):

```bash
# Test 1: Remove CSRF token entirely
curl -s -X POST -b "session=abc123" \
  -d "email=attacker@evil.com" \
  "https://target.example.com/api/account/change-email" -w "%{http_code}"

# Test 2: Invalid CSRF token
curl -s -X POST -b "session=abc123" \
  -d "email=attacker@evil.com&csrf_token=invalid" \
  "https://target.example.com/api/account/change-email" -w "%{http_code}"

# Test 3: No Referer / evil Referer
curl -s -X POST -b "session=abc123" \
  -H "Referer: https://evil.example.com" \
  -d "email=attacker@evil.com&csrf_token=valid_token" \
  "https://target.example.com/api/account/change-email" -w "%{http_code}"

# Check SameSite on session cookie
curl -s -I "https://target.example.com/login" | grep -i "set-cookie"
```

**Defenses that should be present:** anti-CSRF token (synchronizer pattern), `SameSite=Strict` on session cookies, `Origin`/`Referer` header validation, custom headers (`X-Requested-With`) for AJAX.

## 4. SQL Injection Detection

Test every parameter that reaches the database (URL, body, headers, cookies, JSON):

```bash
# Error-based: inject a single quote and watch for SQL errors
curl -s "https://target.example.com/page?id=1'" | grep -iE "sql syntax|ORA-|unterminated|PostgreSQL|MySQL"

# Boolean-based: compare responses for true vs false
curl -s "https://target.example.com/page?id=1 AND 1=1"   # true
curl -s "https://target.example.com/page?id=1 AND 1=2"   # false
# Different content length/status = injectable

# Time-based: confirm with delay
curl -s "https://target.example.com/page?id=1 AND SLEEP(5)--"   # MySQL
```

**Remediation:** parameterized queries (never string concatenation), input validation, least-privilege DB user, WAF rules as defense-in-depth.

## 5. XSS Detection

Test for reflected/stored XSS in any input that renders back to the page:

```bash
# Check if input is reflected unsanitized
curl -s "https://target.example.com/search?q=<script>alert(1)</script>" | grep -i "<script>"
```

**Where to look:** `innerHTML`, `dangerouslySetInnerHTML`, `v-html`, template interpolation, URL fragments, error pages, search results.

**Fix:** context-aware output encoding (`textContent` instead of `innerHTML`, HTML-escape on render), strong CSP.

## 6. CORS Misconfiguration

```bash
# Check if the server reflects arbitrary origins
curl -s -I -H "Origin: https://evil.example.com" \
  "https://target.example.com/api/data" | grep -i "access-control-allow-origin"

# Check credentials with wildcard origin
curl -s -I -H "Origin: https://evil.example.com" \
  -H "Access-Control-Request-Method: POST" \
  "https://target.example.com/api/data" | grep -iE "access-control"
```

**Red flags:** `Access-Control-Allow-Origin: *` with credentials, reflected arbitrary origins, `Access-Control-Allow-Credentials: true` without strict origin validation.

## 7. Secret Scanning (Gitleaks)

Scan your own repos before secrets enter history:

```bash
# Install gitleaks
brew install gitleaks   # macOS
# or: https://github.com/gitleaks/gitleaks/releases

# Full history scan
gitleaks detect --source . --report-format json --report-path gitleaks-report.json -v

# Pre-commit: scan staged changes only
gitleaks protect --staged --report-format json --redact
```

**Pre-commit hook** (`.pre-commit-config.yaml`):
```yaml
repos:
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.21.2
    hooks:
      - id: gitleaks
        entry: gitleaks protect --staged --verbose --redact
        language: golang
        pass_filenames: false
```

**Custom rules** (`.gitleaks.toml`) for internal patterns:
```toml
[[rules]]
id = "internal-api-token"
regex = '''(?i)x-internal-token["\s:=]+["']?([a-zA-Z0-9_\-]{40,})["']?'''
entropy = 3.5
keywords = ["x-internal-token"]
```

If a secret is found: rotate it immediately, remove from git history with `git-filter-repo`, force-push (coordinate with team), add a rule.

## 8. Output Format for Findings

```
## Finding: <vulnerability>
**Severity**: Critical | High | Medium | Low
**Location**: <URL or file:line>
**Parameter**: <affected input>
**Description**: <what is vulnerable>
**Proof of Concept**: <request that demonstrates it>
**Remediation**: <specific fix>
```

Never exfiltrate real customer data during a proof of concept — record counts and schema only.

## Source

Adapted from [mukul975/anthropic-cybersecurity-skills](https://github.com/mukul975/anthropic-cybersecurity-skills) (Apache-2.0, 818 skills). Web-relevant patterns extracted: security-headers-audit, csrf-attack-simulation, sql-injection-vulnerabilities, secret-scanning-with-gitleaks, cors-misconfiguration, indirect-prompt-injection.
