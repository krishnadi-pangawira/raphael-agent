"""Route bulk request payloads around the OpenAI SDK's request transform (#93650).

``responses.create`` and ``chat.completions.create`` both re-walk the whole request
body against their TypedDict/union param graph client-side, with the GIL held,
before any byte leaves the process. #93650 documents that walk wedging for 12+
hours on a ~1.4 MB conversation — starving the TTFB/stale watchdogs whose job is
to rescue this exact call; the hang is pre-network, so no socket kill helps.

Raphael assembles these payloads from JSON round-trips, so they are already wire
format and the walk has nothing to convert. The SDK merges ``extra_body`` into
the JSON body *after* the transform (``_base_client._build_request``), so moving
the bulk fields there skips the walk and yields the same request bytes.
"""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlparse

# Bulk request fields carrying the conversation payload, per API family. Everything
# else is scalar configuration the SDK transform handles in microseconds.
RESPONSES_BYPASS_FIELDS = ("input", "tools")
CHAT_COMPLETIONS_BYPASS_FIELDS = ("messages", "tools")

# One hatch for both API families (established by #93650); restores the typed SDK path.
ESCAPE_HATCH_ENV = "RAPHAEL_CODEX_SDK_TRANSFORM"


def _is_plain_json_data(value: Any) -> bool:
    """True when ``value`` is purely JSON wire types; pydantic models / generators must keep the typed SDK path."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return True
    if isinstance(value, dict):
        return all(isinstance(key, str) and _is_plain_json_data(item) for key, item in value.items())
    if isinstance(value, list):
        return all(_is_plain_json_data(item) for item in value)
    return False


def bypass_sdk_request_transform(
    request_kwargs: dict,
    fields: tuple[str, ...] = RESPONSES_BYPASS_FIELDS,
    *,
    keep_slots: bool = False,
) -> dict:
    """Move wire-format bulk ``fields`` into ``extra_body``.

    Returns ``request_kwargs`` itself when nothing is safe to move, so callers use
    the result unconditionally. ``keep_slots`` leaves an empty-list placeholder in
    the typed kwargs for each moved field: it satisfies ``@required_args``
    (``messages`` on chat.completions) and keeps the field's position in the JSON
    body, so the bytes — and therefore any byte-keyed prompt cache — are unchanged.
    """
    if os.environ.get(ESCAPE_HATCH_ENV, "").strip().lower() in {"1", "true", "yes", "on"}:
        return request_kwargs
    moved = {f: request_kwargs[f] for f in fields
             if isinstance(request_kwargs.get(f), (dict, list)) and _is_plain_json_data(request_kwargs[f])}
    if not moved:
        return request_kwargs
    bypassed = {key: ([] if keep_slots else value) if key in moved else value
                for key, value in request_kwargs.items() if keep_slots or key not in moved}
    extra_body = bypassed.get("extra_body")
    merged = dict(extra_body) if isinstance(extra_body, dict) else {}
    # An explicit caller-provided extra_body entry keeps precedence (SDK post-transform merge).
    bypassed["extra_body"] = {**merged, **{f: v for f, v in moved.items() if f not in merged}}
    return bypassed


def bypass_chat_sdk_request_transform(request_kwargs: dict, client: Any) -> dict:
    """Chat-completions bypass, gated on the real OpenAI SDK.

    Only the SDK performs the transform and only the SDK merges ``extra_body``
    afterwards. Raphael also drives chat-shaped facades that are NOT the SDK (the
    in-process MoA aggregator, test stand-ins); handing those an ``extra_body`` they
    never merge would silently send an empty conversation.
    """
    completions = getattr(getattr(client, "chat", None), "completions", None)
    if completions is None or not type(completions).__module__.startswith("openai."):
        return request_kwargs
    bypassed = bypass_sdk_request_transform(request_kwargs, CHAT_COMPLETIONS_BYPASS_FIELDS, keep_slots=True)
    # LOCAL PATCH (9router-go): its deepseek-web executor declares Thinking bool with JSON tag
    # thinking, so {"type": "enabled"} fails json.Unmarshal and every call returns HTTP 502.
    # Port-scoped: zai/kimi and other providers require these fields. Re-apply after `raphael update`.
    parsed = urlparse(str(getattr(client, "base_url", "") or ""))
    # 9router-go's own port only: any other loopback endpoint (llama.cpp on :8080) keeps these.
    if parsed.hostname not in {"127.0.0.1", "localhost", "::1"} or parsed.port != 20130:
        return bypassed
    bypassed.pop("thinking", None)
    extra = bypassed.get("extra_body")
    if isinstance(extra, dict):
        extra.pop("thinking", None)
    # ``reasoning_effort`` deliberately SURVIVES this strip: it is the string field
    # ``agent/transports/chat_completions.py::_local_9router_reasoning_effort`` adds for the
    # DeepSeek lanes after ``_strip_bool_thinking``, and these executors answer at
    # reasoning_tokens=0 without it. Only the bool-shaped ``thinking`` unmarshal-fails Go's
    # ``Thinking bool`` (HTTP 502); a string effort parses fine and the codebuddy transform
    # mirrors it upstream as ``reasoning_summary: "auto"``. Popping it here silently
    # disables thinking on every local-9router DeepSeek lane, whatever config.yaml says.
    return bypassed
