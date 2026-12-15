---
title: "Duckdb Hybrid Search — Hybrid FTS + vector search over markdown vaults with DuckDB"
sidebar_label: "Duckdb Hybrid Search"
description: "Hybrid FTS + vector search over markdown vaults with DuckDB"
---

{/* This page is auto-generated from the skill's SKILL.md by website/scripts/generate-skill-docs.py. Edit the source SKILL.md, not this page. */}

# Duckdb Hybrid Search

Hybrid FTS + vector search over markdown vaults with DuckDB.

## Skill metadata

| | |
|---|---|
| Source | Optional — install with `raphael skills install official/data-science/duckdb-hybrid-search` |
| Path | `optional-skills/data-science/duckdb-hybrid-search` |
| Version | `1.0.0` |
| Author | Raphael |
| License | MIT |
| Platforms | linux, macos, windows |
| Tags | `duckdb`, `hybrid-search`, `vault`, `fts`, `vector` |

## Reference: full SKILL.md

:::info
The following is the complete skill definition that Raphael loads when this skill is triggered. This is what the agent sees as instructions when the skill is active.
:::

-

# DuckDB Hybrid Search over Markdown Vaults

## When to Use
You need semantic+keyword search over markdown files (e.g. an Obsidian/Silica vault) and want to keep everything in one DuckDB file, incrementally indexed, with hybrid ranking. Do not use this skill when you need a new database, a vault plugin, or an MCP rewrite — those are out of scope.

## Trigger
Use when you need semantic+keyword search over markdown files (e.g. an Obsidian/Silica vault) and want to keep everything in one DuckDB file, incrementally indexed, with hybrid ranking.

Build hybrid (FTS BM25 + vector similarity) search over a markdown vault using DuckDB's `fts` and `vss` extensions on the same database connection. No new database, no vault plugin, no MCP rewrite.

## Always-on rules

- **Python, not Rust.** For a personal vault the bottleneck is embedding inference and disk I/O, not DuckDB query speed. Add Rust only as a PyO3/CLI for the embedding batch step if profiling proves it necessary.
- **One database.** Store FTS text and vectors in the same DuckDB `pages` table. Do not spin up a second vector store.
- **No vault plugin and no MCP rewrite.** The intelligence layer reads markdown files directly and writes to a sidecar DuckDB file; it does not modify Silica/Obsidian or the DuckBrain MCP server.
- **Incremental by default.** Track `st_mtime_ns` per filepath; reindex only changed files. Full rebuild only when explicitly requested.
- **Embeddings are lazy.** Do not pull sentence-transformers (~2GB torch/CUDA) unless the user confirms. Provide a deterministic stub embedder so the pipeline runs and the hybrid query path can be tested without semantic vectors.
- **Hybrid score fusion.** Normalize BM25 to `1/(1+|score|)` and cosine distance to `1 - distance/2`, then combine with configurable weights (default 0.5/0.5). Never mix raw BM25 and raw distance on different scales.

## Procedure

1. **Create the project skeleton.** `uv init --no-readme --no-package`, then add only `duckdb` to dependencies. Do not add sentence-transformers yet.
2. **Define the schema.** One table:
   ```sql
   CREATE TABLE IF NOT EXISTS pages (
     filepath  VARCHAR PRIMARY KEY,
     title     VARCHAR,
     kind      VARCHAR,
     tags      VARCHAR,
     body      VARCHAR,
     created   VARCHAR,
     updated   VARCHAR,
     mtime     VARCHAR,
     embedding FLOAT[384]
   );
   CREATE INDEX IF NOT EXISTS idx_pages_kind ON pages(kind);
   ```
3. **Enable extensions.** On every connection: `INSTALL vss; LOAD vss; SET hnsw_enable_experimental_persistence=true;` (required for HNSW on file-based DuckDB; in-memory does not need it).
4. **Scan the vault.** Glob `**/wiki/{kind}/*.md` and `**/daily/*.md`. Parse YAML frontmatter for `title`, `tags`, `created`, `updated`, `item-type`. Skip files without `item-type` for wiki pages. Daily notes derive metadata from filename stem.
5. **Build index.** For each page, compare `st_mtime_ns` to stored mtime. Skip unchanged. For changed/new pages, compute embedding (stub or real), then `INSERT ... ON CONFLICT(filepath) DO UPDATE`. After all inserts, run `PRAGMA create_fts_index('pages', 'filepath', 'title', 'tags', 'body')` (drop first if rebuilding).
6. **Hybrid query.** Run two subqueries against the same connection:
   - FTS: `SELECT ..., CAST(fts_main_pages.match_bm25(filepath, $query) AS DOUBLE) FROM pages WHERE ...`
   - Vector: `SELECT filepath, array_cosine_distance(embedding, $query_emb::FLOAT[384]) FROM pages ORDER BY ... LIMIT limit*3`
   Fuse results by filepath, normalize both scores to 0–1, combine with weights, sort descending, return top K.
7. **Self-check.** Run `__main__` that does full rebuild, incremental (expect all skipped), and a sample search. Print counts and top results.

## Pitfalls

- **HNSW on file DB fails without the persistence flag.** `BinderError: HNSW indexes can only be created in in-memory databases` — set `hnsw_enable_experimental_persistence=true` before creating the index on a file-backed DuckDB.
- **`match_bm25` returns a string, not a number.** Cast with `CAST(... AS DOUBLE)` before arithmetic, or convert in Python with `float()`.
- **fts result column order.** `match_bm25` is the 8th column (index 7) in the FTS subquery — body is index 4, created 5, updated 6, bm25_score 7. Do not hardcode the wrong index.
- **FTS index already exists.** `PRAGMA create_fts_index` errors if an FTS index exists. `PRAGMA drop_fts_index('pages')` first, or pass `overwrite=1`.
- **Read-only connection cannot run CREATE.** `open_db(read_only=True)` must skip `SET hnsw...` and `SCHEMA` execution; use a separate read-write connection for indexing.
- **Stub embedder is not semantic.** Hash-based vectors produce no real clustering; vector search returns effectively random order until a real embedding model is wired in.

## references/

- `references/embedding-options.md` — local vs cloud embedding models, dependency sizes, privacy tradeoffs.
- `references/jev-rerank.md` — TypeSafe Jev System One client stub, Choice/Score/Noul types, privacy warning for vault text leaving the machine.
