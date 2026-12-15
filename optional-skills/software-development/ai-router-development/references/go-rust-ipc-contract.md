# Go/Rust IPC Contract

## Boundary
The Rust engine is transport-agnostic: it does not import Go types. Go owns the HTTP server; Rust owns routing, translation, compression, skills.

## Communication
Unix socket or localhost HTTP between Go server and Rust engine.

## EngineRequest (Go → Rust)
| field | type | description |
|---|---|---|
| `model` | string | `provider/model` identifier |
| `messages` | []Value | OpenAI-format messages |
| `stream` | bool | SSE streaming requested |
| `temperature` | *float64 | sampling temperature |
| `max_tokens` | *int64 | max output tokens |
| `tools` | []Value | tool definitions |
| `deepseek_mode` | bool | enable DSML translation (required field — always send it) |
| `action` | *string | internal action for dashboard reads/writes: `list_connections`, `list_combos`, `list_api_keys`, `db_stats`, `usage_stats`, `update_connection`, `compress` |
| `data` | *Value | action payload, e.g. `{"id": …, "active": bool}` for `update_connection` |

## EngineResponse (Rust → Go)
| field | type | description |
|---|---|---|
| `provider` | string | upstream provider name |
| `model` | string | resolved model |
| `connection_id` | *string | account used |
| `status` | uint16 | HTTP status |
| `headers` | [(string, string)] | response headers |
| `body` | Value | response body |

## Pitfalls
- Engine must not import Go types — decoupling enables a future pure-Rust `axum` pivot without rewriting the engine.
- Stream SSE byte-by-byte; never buffer whole LLM responses.
- Fail-open: compression/translation errors return the body untouched.
- The action contract is hand-maintained on both sides with no compiler check across the boundary — see the SKILL.md pitfalls for the write-both-sides-in-one-edit rule and connection-id vs provider-id semantics.