# DeepSeek DSML Tool-Calling Translation

## Format
DeepSeek's DSML (Domain-Specific Markup Language) wraps tool calls in XML-like tags inside message content:

```
<tool_call name="get_weather">{ "city": "Beijing" }</tool_call>
```

## Translation
- **to_dsml**: Convert internal OpenAI-format `tool_calls` array into DSML tags appended to message content. Each tool call becomes `<tool_call name="{name}">{args}</tool_call>`.
- **from_dsml**: Parse `<tool_call name="...">...</tool_call>` tags from response content back into internal `tool_calls` array. Strip tags from content, leaving plain text.

## Configuration
- Toggle via `deepseek_mode` config flag (default `false`).
- When enabled, requests to DeepSeek providers use `to_dsml` before sending; responses use `from_dsml` before returning to client.
- Do not strip `thinking`/`reasoning_effort` from Raphael requests — the router accepts both bool and object spellings of `thinking`.

## Pitfalls
- DSML tags must be balanced; malformed tags result in failed parse and the content is returned as-is (fail-open).
- Tool call arguments must be valid JSON inside the tags.
- Multiple tool calls in one message are supported; each gets its own tag pair.