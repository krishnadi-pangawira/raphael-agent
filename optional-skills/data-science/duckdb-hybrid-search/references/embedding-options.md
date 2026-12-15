# Embedding options for DuckDB hybrid search

Embedding model choice is the biggest dependency decision in the pipeline. It is not
semantically part of DuckDB or the FTS index — it is a separate layer that produces the
`FLOAT[384]` vectors stored in `pages.embedding`.

## Option 1: sentence-transformers / all-MiniLM-L6-v2 (local, high quality)

- **Model:** `sentence-transformers/all-MiniLM-L6-v2` — 384-dim, ~80 MB model file
- **Dependency:** `sentence-transformers` pulls `torch` (~514 MB CUDA build on this host), `transformers`, `tokenizers`, `scipy`, `scikit-learn`, `triton`, and multiple `nvidia-cuda-*` packages (~2 GB total download)
- **Latency:** First load is slow (torch init + model load); per-batch encode is fast on GPU
- **Privacy:** Fully local — no text leaves the machine
- **Use when:** You want real semantic vectors and can afford the dependency weight. Best for a persistent intelligence layer you query daily.

## Option 2: fastembed / ONNX (local, lighter)

- **Model:** `Qdrant/bm42-base` or `sentence-transformers/paraphrase-MiniLM-L6-v2` via ONNX
- **Dependency:** `fastembed` or `onnxruntime` — much smaller than torch, CPU-friendly
- **Privacy:** Fully local
- **Use when:** You need local embeddings but want to avoid the 2 GB torch/CUDA pull. Tradeoff: slightly lower retrieval quality than all-MiniLM-L6-v2.

## Option 3: Cloud embedding API (OpenAI, Cohere, etc.)

- **Dependency:** Only an HTTP client (`httpx` or `requests`) — tiny
- **Privacy:** Vault text leaves the machine. Same concern as Jev — check the user's tolerance before enabling.
- **Use when:** Local inference is unacceptable due to hardware limits, and the user accepts cloud processing of vault contents.

## Option 4: Stub embedder (testing only)

- **Dependency:** None — pure Python `hashlib`
- **Quality:** Deterministic hashes, zero semantic similarity. Vector search returns effectively random order.
- **Use when:** Testing the hybrid query pipeline end-to-end before deciding on a real model. Never ship with this as the only embedder.

## Standing rule

Do not install sentence-transformers by default. Keep the stub embedder as the default and add the real model only after the user confirms the embedding approach. Update `EMBED_MODEL` env var and re-run `build_index(full_rebuild=True)` to swap models.
