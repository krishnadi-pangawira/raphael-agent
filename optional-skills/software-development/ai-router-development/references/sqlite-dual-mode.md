# SQLite Dual-Mode State

## Shared mode (default)
- Points at `~/.9router/db/data.sqlite` — same schema v2 as 9router / 9router-go.
- Providers, combos, API keys, usage history carry over; all three routers interoperate on one data dir.
- Oxide Router may add its own tables (`skills`, `deepseek_mode_config`) without touching known tables.
- Go owns SQLite writes; Rust engine reads via Go or direct read-only file access.

## Own mode (opt-in)
- Set `DATA_DIR` or `DB_PATH` env var to a custom location.
- Creates an independent `data.sqlite` with the same schema v2.
- Fully isolated from 9router / 9router-go.

## Schema v2 tables
| table | holds |
|---|---|
| `settings` | single row `id=1`, one JSON blob (strategy defaults, feature flags) |
| `providerConnections` | one row per wired account: `provider`, `authType`, `isActive`, `priority`, `data` JSON |
| `providerNodes` | custom provider nodes `(id, type, name, data)` |
| `proxyPools` | proxy pool definitions `(id, isActive, testStatus, data)` |
| `apiKeys` | gateway keys `(key, keyDisplay, isActive)` authenticating `/v1` calls |
| `combos` | named model lists `(id, name UNIQUE, kind, models JSON, createdAt, updatedAt)` |
| `kv` | scoped key/value `(scope, key, value)` |
| `usageHistory` | per-request token/cost/status records |
| `usageDaily` | daily token/request rollups per model |
| `requestDetails` | per-request status and latency |

## Write discipline
- Back up first: `cp ~/.9router/db/data.sqlite ~/.9router/db/data.sqlite.bak`.
- Combos and `kv` entries are read per request — INSERT/UPDATE takes effect with no restart.
- Prefer adding new rows over editing existing ones; leave user's existing combos/connections alone unless asked.