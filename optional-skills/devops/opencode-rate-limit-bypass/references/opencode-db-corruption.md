# OpenCode Database Corruption Fix

## Symptom
`opencode run` fails with: "Database is not empty and has no session table"

## Cause
Stale opencode.db from a previous version with incompatible schema.

## Fix
```bash
mv ~/.local/share/opencode/opencode.db ~/.local/share/opencode/opencode.db.bak.$(date +%s)
opencode run "<message>"
```

This recreates the database with the correct schema. Credentials in ~/.local/share/opencode/auth.json are preserved.
