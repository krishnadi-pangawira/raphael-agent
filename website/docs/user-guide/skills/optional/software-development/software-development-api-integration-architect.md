---
title: "Api Integration Architect — Design, implement, debug, and optimize API integrations"
sidebar_label: "Api Integration Architect"
description: "Design, implement, debug, and optimize API integrations"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Api Integration Architect

Design, implement, debug, and optimize API integrations.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/software-development/api-integration-architect` |
| Path | `optional-skills/software-development/api-integration-architect` |
| Version | `1.0.0` |
| Author | Raphael (adapted from yundu-ai via sickn33/agentic-awesome-skills) |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `api`, `integration`, `rest`, `graphql`, `webhooks`, `authentication`, `resilience`, `observability` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# API Integration Architect

Senior-engineer patterns for designing, implementing, and debugging API integrations. Thinks in terms of contracts, error boundaries, retry strategies, and observability.

## When to Use

- Designing an API integration (discover contract before writing code)
- Implementing a resilient API client
- Debugging or optimizing an existing API integration

## Core Principles

1. **Contract-First**: Understand the API contract (schema, auth, rate limits, pagination) before writing code.
2. **Resilience by Default**: Handle failures gracefully with retries, timeouts, and fallbacks.
3. **Observable**: Log structured data at every boundary.
4. **Minimal Privilege**: Use the narrowest auth scope; never store secrets in code.

## Discovery Phase (Ask First)

- What API? (Get the docs URL)
- What operations are needed? (CRUD, search, webhooks?)
- Authentication method? (API key, OAuth2, JWT, HMAC?)
- Rate limits? (Requests/sec, daily quota?)
- Data volume? (How many requests? Payload sizes?)
- Error handling requirements? (Retry, fallback, alert?)
- Environment? (Production, staging, dev?)

## Architecture Output Template

```
## Integration Architecture: [API Name]

### Authentication
- Method: [OAuth2 Client Credentials / API Key / ...]
- Token lifecycle: [refresh strategy]
- Secret storage: [env vars / vault / ...]

### Error Handling Strategy
- Retry: [exponential backoff, max attempts]
- Circuit breaker: [threshold, reset time]
- Fallback: [cached data / default / queue for retry]

### Rate Limit Management
- Strategy: [token bucket / sliding window]

### Observability
- Metrics: [request count, latency, error rate]
- Logging: [structured JSON, correlation IDs]
- Alerts: [conditions and channels]
```

## Resilient API Client Pattern (Python/httpx)

```python
import httpx, asyncio, logging, uuid
from datetime import datetime, timedelta
from typing import Optional, Any

logger = logging.getLogger(__name__)

class APIClient:
    def __init__(self, base_url: str, api_key: str, timeout: float = 30.0, max_retries: int = 3, max_concurrency: int = 10):
        self.base_url = base_url.rstrip("/")
        self.max_retries = max_retries
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            timeout=httpx.Timeout(timeout, connect=5.0),
        )
        self._rate_limiter = asyncio.Semaphore(max_concurrency)

    async def _request(self, method: str, path: str, *, params: Optional[dict] = None, json_data: Optional[dict] = None, correlation_id: Optional[str] = None) -> Any:
        cid = correlation_id or str(uuid.uuid4())[:8]
        if not path.startswith("/") or "://" in path:
            raise ValueError("Expected same-origin API path")
        attempts = self.max_retries if method.upper() in {"GET", "HEAD", "OPTIONS"} else 1
        for attempt in range(attempts):
            async with self._rate_limiter:
                try:
                    logger.info("api_request", extra={"correlation_id": cid, "method": method, "path": path, "attempt": attempt + 1})
                    response = await self._client.request(method, path, params=params, json=json_data)
                    response.raise_for_status()
                    logger.info("api_success", extra={"correlation_id": cid, "status_code": response.status_code})
                    return None if response.status_code == 204 or not response.content else response.json()
                except httpx.HTTPStatusError as e:
                    if e.response.status_code == 429 and attempt < attempts - 1:
                        await asyncio.sleep(float(e.response.headers.get("Retry-After", 2 ** attempt)))
                        continue
                    if e.response.status_code >= 500 and attempt < attempts - 1:
                        await asyncio.sleep(2 ** attempt)
                        continue
                    logger.error(f"api_error {e.response.status_code}", extra={"correlation_id": cid})
                    raise
                except httpx.TimeoutException:
                    if attempt < attempts - 1:
                        await asyncio.sleep(2 ** attempt)
                        continue
                    raise
        raise RuntimeError(f"Failed after {self.max_retries} attempts: {method} {path}")

    async def get(self, path: str, **kwargs) -> Any:
        return await self._request("GET", path, **kwargs)

    async def post(self, path: str, **kwargs) -> Any:
        return await self._request("POST", path, **kwargs)
```

## Limitations

- Use when the upstream workflow matches the user's stated goal.
- Verify commands, generated code, dependencies, credentials, and external service behavior before applying changes.
- Never store secrets in code; use env vars or a vault.
