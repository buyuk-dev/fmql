---
id: '0014'
title: Align docs/fmql-semantic.md with the code
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: '"Dependencies" (lines 7–9) lists what `packages/fmql-semantic/pyproject.toml` declares: `fmql>=0.2`, `litellm`, `apsw` (all SQLite access), `sqlite-vec`, and the optional `progress` extra (`tqdm`).'
    state: open
  - id: ac-2
    text: 'The CLI surface (lines 13, 30–74, 81, 116–118 and 142) uses only options that `fmql index` and `fmql search` have: the workspace through `-w`, `--field` (repeatable) or `--option fields=a,b`, and the settings as `--option` keys (`model`, `api_base`, `api_key`, `batch_size`, `concurrency`, `max_tokens`, `env`, `reranker_model`, `no_rerank`, `dense_only`, `sparse_only`); and it offers no option that forces rerank on, since none exists.'
    state: open
  - id: ac-3
    text: '"Build requirements" (lines 95–96) say that the index is written in place in SQLite WAL mode and committed after each embedding batch, so an interrupted build keeps the batches already committed (no temp file and no rename), and that the progress bar needs the `progress` extra and a terminal on stderr.'
    state: open
  - id: ac-4
    text: '"Querying" (line 106) and "Score semantics" (line 122) say that dense retrieval uses sqlite-vec''s default L2 distance and scores by its negation, not cosine similarity, and that sparse-only scores are the negated FTS5 `bm25()` value.'
    state: open
  - id: ac-5
    text: 'The rerank candidate count (lines 109 and 112) is named `reranker_top_n` (option) and `FMQL_RERANKER_TOP_N`, default 50.'
    state: open
  - id: ac-6
    text: '"Index format" (lines 130–136) lists the tables the code creates: `meta`, `packets(id, packet_id UNIQUE, content_hash, indexed_at)`, `vectors` and `packets_fts`, with `packets.id` the shared rowid of `vectors` and `packets_fts`, and no `packet_vectors` table.'
    state: open
  - id: ac-7
    text: '"Testing" (lines 149, 154 and 155) says that the tests replace `litellm.aembedding` and `litellm.arerank` with fakes in `packages/fmql-semantic/tests/conftest.py` (not LiteLLM custom providers), that there are no live smoke tests, and that CI''s coverage gate for this package is 0.'
    state: open
  - id: ac-8
    text: '"Error handling" (line 142) gives what the missing-model error says: it names `FMQL_EMBEDDING_MODEL`, `--option env=`, `--option model=` and the LiteLLM docs URL, and for a query suggests `--option sparse_only=true`.'
    state: open
  - id: ac-9
    text: 'Only `docs/fmql-semantic.md` changes.'
    state: open
---

# Align docs/fmql-semantic.md with the code

## Goal

Make `docs/fmql-semantic.md`, the design of the semantic search backend, describe the options, storage and behaviour that exist, with no change to the code.

## Notes

Found by the documents stage of onboarding on 2026-12-15 (`.wanda/architecture/documents.md`, "`docs/fmql-semantic.md`"). The document began as the plugin's spec; its configuration table, retrieval pipeline and error rules still describe `packages/fmql-semantic/`, so it is treated as a living document. The "Deliverables" list (an Azure walkthrough, a troubleshooting guide, a blog post) names things that are not in the repository; that is a plan, not a claim about the code, and it can stay or be marked as the original plan.

- **Dependencies (ac-1).** `packages/fmql-semantic/pyproject.toml`: `apsw>=3.42` and `[project.optional-dependencies] progress = ["tqdm>=4"]`. All SQLite access goes through `packages/fmql-semantic/src/fmql_semantic/_sqlite.py` over apsw (ADR 0020; the 0.1.3 CHANGELOG entry).
- **Options (ac-2).** `index_cmd` and `search_cmd` in `packages/fmql/src/fmql/cli/cmd_index.py` define the flags; there is no positional workspace and no `--fields`, `--model`, `--api-base`, `--api-key`, `--batch-size`, `--concurrency`, `--max-tokens`, `--env`, `--rerank`, `--no-rerank`, `--dense-only`, `--sparse-only` or `--reranker-model`. The plugin's keys are `_BUILD_KEYS` and `_QUERY_KEYS` in `packages/fmql-semantic/src/fmql_semantic/config.py`; `fields` accepts a comma-separated string or a list. Rerank runs when a reranker model is set and `no_rerank` is not. `packages/fmql-semantic/README.md` already uses the `--option` forms.
- **Writes (ac-3).** `storage/connection.py` sets `PRAGMA journal_mode=WAL` and `synchronous=NORMAL` and opens the target file itself; `backend.py`/`storage/writer.py` commit per batch. `packages/fmql-semantic/tests/test_build.py` has a test where a failed batch leaves earlier batches committed. `progress.py` shows tqdm only when `sys.stderr.isatty()` and tqdm imports.
- **Scores (ac-4).** `storage/schema.py`: `vec0(embedding float[{dim}])` with no `distance_metric` (L2 is sqlite-vec's default); `dense.py` returns `-float(distance)`; `sparse.py` returns the negated `bm25(packets_fts)`.
- **Rerank count (ac-5).** `Config.reranker_top_n = 50`; `backend.py` takes `fused[: cfg.reranker_top_n]`. `fetch_k = cfg.fetch_k or max(k * 4, 50)` matches the document.
- **Tables (ac-6).** `storage/schema.py` creates `meta`, `packets`, `packets_fts` and `vectors`; `.wanda/architecture/architecture.md` ("Contracts" → `semantic` ↔ disk) lists their columns.
- **Tests (ac-7).** `packages/fmql-semantic/tests/conftest.py` patches `litellm.aembedding` and `litellm.arerank` with `tests/fakes/provider.py`; `FMQL_LIVE_TESTS` appears nowhere in the repository; `.github/workflows/ci.yml` sets `cov_threshold: "0"` for `fmql-semantic`.
- **Missing model (ac-8).** `resolve_config` in `config.py` raises `ConfigError("missing embedding model: set FMQL_EMBEDDING_MODEL, --option env=path/to/.env, or --option model=<litellm-model>. …")`, with the LiteLLM URL for builds and the `sparse_only` hint for queries. A missing dotenv file is a `ConfigError` (`dotenv.py`), as the document says.
