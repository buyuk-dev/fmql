# fmql-semantic — Spec

Hybrid retrieval plugin for fmql: dense (embeddings) + sparse (BM25), fused with RRF, with optional cross-encoder reranking. Separate pip-installable package. Registers via `fmql.search_index` entry point.

## Dependencies

The package file (`packages/fmql-semantic/pyproject.toml`) declares:

- `fmql>=0.3.0`
- `litellm>=1.40` (embeddings and reranking)
- `apsw>=3.42` (all SQLite access; the backend never imports Python's `sqlite3`. apsw ships its own SQLite with extension loading enabled)
- `sqlite-vec>=0.1.6` (dense vector storage; BM25 via SQLite's built-in FTS5)

Optional extra `progress`: `tqdm>=4`, for the build's progress bar (`pip install 'fmql-semantic[progress]'`).

## Configuration

Settings come from environment variables, a dotenv file (`--option env=PATH`), or `--option KEY=VALUE`. Precedence: `--option` > dotenv > process env > defaults. `fmql index`'s `--field` and `--force` set the `fields` and `force` options only when `--option` does not.

A dotenv file also puts every key it holds into the process environment, without overriding a key already set there, so it can carry provider credentials too.

### Env vars

| Variable | `--option` key | Required | Default | Purpose |
|---|---|---|---|---|
| `FMQL_EMBEDDING_MODEL` | `model` | yes | — | LiteLLM embedding model string. A query with `sparse_only=true` needs none. |
| `FMQL_EMBEDDING_API_BASE` | `api_base` | no | provider default | Override API base URL (also used for reranking). |
| `FMQL_EMBEDDING_API_KEY` | `api_key` | no | provider default | Override API key (also used for reranking). |
| `FMQL_EMBEDDING_BATCH_SIZE` | `batch_size` | no | 100 | Packets per embedding call. |
| `FMQL_EMBEDDING_CONCURRENCY` | `concurrency` | no | 4 | Max concurrent embedding requests. |
| `FMQL_EMBEDDING_MAX_TOKENS` | `max_tokens` | no | 8000 | Per-packet truncation before embedding. |
| `FMQL_RERANKER_MODEL` | `reranker_model` | no | unset | LiteLLM rerank model. Setting this turns reranking on for hybrid queries. |
| `FMQL_RERANKER_TOP_N` | `reranker_top_n` | no | 50 | Rerank candidate count: fused candidates sent to the reranker. |

Standard LiteLLM provider env vars (`OPENAI_API_KEY`, `VOYAGE_API_KEY`, `OLLAMA_API_BASE`, etc.) are read by LiteLLM directly.

## CLI surface

The backend adds no flags of its own: it takes the options `fmql index` and `fmql search` already have, and reads its settings from `--option` keys. An unknown key is an error.

### `fmql index` (semantic backend)

```
--backend semantic        Required.
-w, --workspace PATH      Workspace to index. Default: current directory.
--out LOCATION            Default: <workspace>/.fmql/semantic.db
--force                   Rebuild from scratch (same as --option force=true).
--filter QUERY            Restrict indexing to packets matching this filter.
--field FIELD             Field to index; repeat for more (same as --option fields=a,b).
                          Default: title, summary, name.
-f, --format {text,json}  Stats output format. Default: text.
--option KEY=VALUE        Backend settings; repeatable.
```

Build `--option` keys: `env`, `model`, `api_base`, `api_key`, `batch_size`, `concurrency`, `max_tokens`, `fields`, `force`.

### `fmql search QUERY`

```
--backend semantic
-w, --workspace PATH      No default for the semantic backend: pass -w or --index.
--index LOCATION          Default (only when -w is passed): <workspace>/.fmql/semantic.db
-k INT                    Max results. Default: 10.
-f, --format {paths,json,rows}  Default: paths.
--option KEY=VALUE        Backend settings; repeatable.
```

Query `--option` keys: `env`, `model`, `api_base`, `api_key`, `reranker_model`, `reranker_top_n`, `rerank_required`, `no_rerank`, `dense_only`, `sparse_only`, `fetch_k`.

There is no option to force reranking on: it runs whenever a reranker model is configured, the query is hybrid and `no_rerank` is not set.

## Indexing

For each packet, index the same text into both dense and sparse stores:

```
<first present frontmatter field from the fields list>

<body>
```

Frontmatter field values themselves are not indexed — they're already queryable via fmql's structured layer.

Text longer than `max_tokens * 4` characters (a rough stand-in for counting tokens) is cut to that length, with a single warning per build.

### Build requirements

- Incremental: skip packets whose content hash (over the fields list and the indexed text) is unchanged since last build.
- Packets removed from the workspace, or outside `--filter`, are removed from the index.
- A build writes the index in place (no temp file, no rename), in SQLite WAL mode, and commits after each embedding batch.
- An interrupted build keeps the batches it has committed: the index stays queryable, and re-running skips those packets and embeds the rest.
- The progress bar needs the `progress` extra (`tqdm`) and a terminal (stderr is a TTY); without either, there is none.

### Model pinning

An index is pinned to the embedding model that built it. Building against an existing index with a different model refuses unless `--force` (or `--option force=true`) is passed, which drops every table and rebuilds. The error names both models and suggests `--force`. Queries check the pin too, except with `sparse_only=true`.

## Querying

Default mode: hybrid.

1. **Dense retrieval**: embed the query, nearest-neighbour search in `sqlite-vec` by L2 distance (its default metric, not cosine), return top `fetch_k`, at most 4096: sqlite-vec limits a nearest-neighbour search to 4096 candidates, so a larger `fetch_k` is reduced to 4096.
2. **Sparse retrieval**: split the query into words, quote each and join them with `OR`, BM25 search in FTS5, return top `fetch_k`. Sparse search has no such cap. A query with no words returns nothing.
3. **RRF fusion**: combine the two ranked lists, `k_rrf = 60`; each list adds `1 / (60 + rank)` for a 1-based rank.
4. **Rerank (optional)**: if `reranker_model` is set and `no_rerank` is not, send the top `reranker_top_n` fused candidates through LiteLLM rerank, re-sort by rerank score. Only those candidates are returned.
5. Truncate to `k`, return.

Defaults: `fetch_k = max(k * 4, 50)` per retriever (override with `--option fetch_k=N`), `reranker_top_n = 50` (`FMQL_RERANKER_TOP_N`). A dense `fetch_k` above 4096 is capped at 4096.

### Mode overrides

- `--option dense_only=true`: skip sparse retrieval, fusion and reranking.
- `--option sparse_only=true`: skip dense retrieval, fusion, reranking, and any embedding API call.
- `--option no_rerank=true`: skip reranking even if a reranker model is configured.

`dense_only` and `sparse_only` together are an error.

### Score semantics

Returned `SearchHit.score` is whichever ranker produced the final order:

- reranked: the reranker's relevance score;
- hybrid without rerank: the summed RRF score;
- dense-only: the negated L2 distance (closer is higher), not cosine similarity;
- sparse-only: the negated BM25 score (FTS5's `bm25()` is lower-is-better, so negating it makes higher better).

Scale differs across modes; use for ranking, not thresholding.

### Reranker fallback

If reranking is enabled but the provider call fails, log a warning and return RRF-sorted results. `--option rerank_required=true` changes this to hard fail with `BackendUnavailableError`.

## Index format

Single SQLite file. Contains four tables:

- `meta`: key/value pairs — `format_version`, `backend_version`, `fmql_version`, `built_at`, `embedding_model`, `embedding_dim`, `fields`.
- `packets`: `id` (integer primary key), `packet_id`, `content_hash`, `indexed_at`.
- `vectors`: sqlite-vec `vec0` virtual table, `embedding float[<dimensions>]`.
- `packets_fts`: FTS5 virtual table over the indexed text, tokenizer `unicode61 remove_diacritics 2`.

A row of `packets` shares its id with its rows in `vectors` and `packets_fts`: their rowid is `packets.id`, so no mapping table is needed.

`format_version = 1` at first release. Mismatched format version raises `IndexVersionError` with rebuild instructions.

## Error handling

- Missing embedding model (`FMQL_EMBEDDING_MODEL` set neither in the environment nor in the dotenv file, and no `--option model=`): the error names `FMQL_EMBEDDING_MODEL`, `--option env=path/to/.env` and `--option model=<litellm-model>`. On a build it also links the LiteLLM docs (https://docs.litellm.ai/docs/embedding/supported_embedding). For a query it also suggests `--option sparse_only=true`, which needs no model.
- Provider errors: re-raised as `BackendUnavailableError` with provider error type in the message. The CLI prints `error: <message>` and exits with code 2; full trace only with `FMQL_DEBUG=1`.
- Model mismatch on existing index: error names both models, suggests `--force`.
- Missing `--option env=` file: hard error.

## Testing

- The tests replace LiteLLM's embedding and rerank calls (`litellm.aembedding`, `litellm.arerank`) with fakes, in an autouse fixture (`tests/conftest.py`, `tests/fakes/`). No real API calls.
- Conformance suite from `fmql.search.conformance` passes.
- RRF correctness: fixed inputs produce hand-computed outputs.
- Mode correctness: `dense_only`, `sparse_only`, hybrid, hybrid+rerank and `no_rerank` each produce expected behaviour.
- Fallback correctness: reranker failure soft-falls-back to RRF; `rerank_required=true` hard-fails.
- CI measures coverage for this package but requires none (its threshold is 0).

### Live tests

Opt-in tests in `packages/fmql-semantic/tests_live/` check the backend against a real embedding model, through the fmql CLI: `fmql index --backend semantic` on a small workspace of notes on clearly different topics exits with code 0 and stores a vector size above 0, and a hybrid search and a dense-only search for text close to one note both return that note first.

- They sit outside the package's `testpaths` and outside `tests/`, so `make test` and CI never collect them, and the fakes never replace the model in them. See [ADR 0027](decisions/0027-live-semantic-tests-sit-outside-the-default-test-run.md).
- Each runs only when `FMQL_LIVE_TESTS=1` is set and an embedding model is configured in `FMQL_EMBEDDING_MODEL`; otherwise it is skipped, and the skip reason names what is missing.
- They read those settings, and the rest of the backend's (`FMQL_EMBEDDING_API_BASE`, `FMQL_EMBEDDING_API_KEY`, …), from the environment, then from `packages/fmql-semantic/.env`, which git ignores; a variable set in the environment wins. `packages/fmql-semantic/.env.example` lists them with empty values: copy it to `.env` and fill it in. Keys and provider URLs go only in `.env`, never in the repository.
- The model they are run with is the local Ollama model `nomic-embed-text`, which needs no key and costs nothing. To set it up once, with Ollama running at its default address:

  ```sh
  ollama pull nomic-embed-text
  ```

- To run them, from the repository root:

  ```sh
  FMQL_LIVE_TESTS=1 FMQL_EMBEDDING_MODEL=ollama/nomic-embed-text make test-live
  ```

  `make test-live` runs `pytest tests_live -rs` in the package, so a skipped run prints why.

## Packaging

- Name: `fmql-semantic`.
- Python: 3.11+.
- Pure Python; no platform-specific wheels of its own (`apsw` and `sqlite-vec` ship theirs).
- Optional extra: `progress` (`tqdm`).
- Entry point: `fmql.search_index` → `semantic = "fmql_semantic:SemanticBackend"`.


## Deliverables

- Package source + tests.
- README (shipped to PyPI).
- Configuration docs covering every env var and flag.
- Provider setup walkthroughs: OpenAI, Voyage, Ollama, Azure.
- Troubleshooting guide: model mismatch, rate limits, missing keys, corrupted index.
- Announcement blog post.
