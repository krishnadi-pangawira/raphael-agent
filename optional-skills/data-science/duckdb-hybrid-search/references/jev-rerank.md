# Jev reranker/gate — client stub and privacy notes

TypeSafe Jev is a "System One" decision model: non-generative, returns typed Choice /
Score / Noul answers with probabilities, ~350 ms latency, fractions of a cent per call.
It is a cloud API — state and passages are sent to TypeSafe's servers.

## Where Jev fits in the hybrid search pipeline

- **Reranker:** After hybrid search returns top-K results (e.g. K=20), ask Jev to Score each passage's relevance on a 0–5 scale. Re-sort by Jev score before presenting to the user or LLM.
- **Gate:** Ask Jev a Noul question — "Is this enough to answer the query?" — before calling a generative LLM. If no, trigger a second retrieval round or agentic search loop.
- **Not an embedding model:** Jev does not produce vectors. It scores/re-ranks retrieved passages; DuckDB `vss` still handles vector retrieval.

## Client stub (in `src/intelligence.py`)

```python
class JevClient:
    def __init__(self, api_key: str | None = None, base_url: str = "https://api.typesafe.ai/v1"):
        self.api_key = api_key or os.environ.get("JEV_API_KEY", "")
        self.base_url = base_url

    def score_relevance(self, query: str, passages: list[dict]) -> list[float]:
        # TODO: implement actual Jev API call
        return [0.5] * len(passages)  # neutral fallback

    def gate_sufficient(self, query: str, passages: list[dict]) -> bool:
        # TODO: implement actual Jev API call
        return True  # fallback: proceed
```

## Privacy warning

Every Jev call sends your query and passages to TypeSafe's servers. For a personal vault
that may contain sensitive notes, this is a real consideration. Before wiring Jev into the
default search path:

1. Confirm the user accepts cloud processing of vault text.
2. If not, use a self-hosted alternative (e.g. Laya — see TypeSafe's Jev vs Laya page) or skip the Jev layer entirely and rely on BM25 + cosine ranking alone.

## Dependencies

- `httpx` or `requests` for the HTTP client (tiny, optional until Jev is enabled)
- `JEV_API_KEY` environment variable
