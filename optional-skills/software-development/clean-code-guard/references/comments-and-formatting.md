# Comments and Formatting

**When to comment, when to delete:** Comments explain *why*, never *what*. Delete any comment that paraphrases the line below it; delete step-number scaffolding; delete commented-out code — version control exists. Match the file's existing style: read the file you're editing and at least one neighbor before writing.

## Better Comments intent tags

Adapted from [VikumKarunathilake/skills](https://github.com/VikumKarunathilake/skills) (MIT). Every non-docstring comment inside a function body must open with a tag placed immediately after the comment delimiter, one space after the delimiter:

| Tag | Meaning | Use when |
|-----|---------|----------|
| `!` | Alert / warning | Security boundary, destructive call, critical invariant, precondition |
| `?` | Query | Reviewer question, ambiguous assumption, unresolved edge case, trade-off |
| `TODO:` | Backlog | Deferred work with scope and success criteria |
| `*` | Highlight | Architectural rationale ("why", not "what") |
| `//` | Deprecated | Dead code or obsolete config scheduled for removal |

Extended tags when the team standard warrants them: `FIXME:`, `BUG:`, `NOTE:`, `INFO:`, `HACK:`, `PERF:`.

### Syntax by language

```
// ! Security: never log raw credentials
// ? Fall back to memory cache if Redis is down?
// * Memoize the diff tree to avoid recomputation
// TODO: Replace with NonNull<T> in v2
// //// Legacy HMAC-SHA1 fallback removed

# ! Requires superuser privilege
# * Idempotent retry loop with exponential backoff

-- ! Concurrent index creation requires exclusive table lock

<!-- ! Do not remove the CSP nonce placeholder -->
```

### Anti-pattern vs standard

```python
# Bad: restates the code
counter = 0  # * Set counter to 0
for item in items:
    # * Log item
    print(item)

# Good: rationale and invariants
# * Reset counter per batch window to prevent buffer overflow in stream consumers
counter = 0
# ! Batch size must not exceed 500 items to avoid upstream HTTP 413
for item in items:
    # * Dispatches asynchronously to avoid blocking the event loop
    process_item_async(item)
```

### Verification checklist

Before committing, every non-docstring comment must:
- start with a valid tag (`!`, `?`, `TODO:`, `*`, `//`) — or be deleted,
- have exactly one space between delimiter and tag,
- never restate the line below it,
- use `!` for destructive or security operations, `?` for reviewer-facing uncertainty.

**Doc-comment tag rule:** never open a `///` doc-list item with `// !` — clippy's `doc_list_break` lint rejects `!` inside `///` lists as an indented doc list item without proper indentation. Use `// *` for architectural rationale in doc comments, and reserve `// !` for function-body alert comments only.

Docstrings (`"""..."""`, `/** ... */`) stay for public API contracts; Better Comments tags stay inside function bodies.