# Git config insteadOf for SSH Fallback

## Purpose
Automatically rewrite HTTPS GitHub URLs to SSH so all git operations use port 22 instead of blocked port 443.

## Config
```bash
git config --global url."git@github.com:".insteadOf "https://github.com/"
```

## Effect
- `git clone https://github.com/user/repo.git` → `git clone git@github.com:user/repo.git`
- `git remote set-url origin https://github.com/user/repo.git` → uses SSH
- Works for clone, pull, push, fetch

## Verification
```bash
git config --global --get-regexp url
# Expected: url.git@github.com:.insteadof https://github.com/
```

## Notes
- Only affects git operations. Web UI, API, and raw.githubusercontent.com still blocked without VPN.
- Requires SSH key registered at github.com/settings/ssh/new
