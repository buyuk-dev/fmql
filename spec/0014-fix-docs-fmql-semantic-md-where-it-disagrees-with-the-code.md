---
$schema: wanda-ide/spec/1
id: '0014'
title: 'Fix docs/fmql-semantic.md where it disagrees with the code'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
batch: semantic-docs
ac:
  - id: ac-1
    text: 'docs/fmql-semantic.md lists the dependencies that fmql-semantic''s package file declares, with `apsw` for all SQLite access and the optional `progress` extra for `tqdm`.'
    state: done
  - id: ac-2
    text: 'docs/fmql-semantic.md uses only options that `fmql index` and `fmql search` have: `-w`, `--field` or `--option fields=a,b`, and `--option` keys for the settings.'
    state: done
  - id: ac-3
    text: 'docs/fmql-semantic.md offers no way to force reranking on, since none exists.'
    state: done
  - id: ac-4
    text: 'docs/fmql-semantic.md says that a build writes the index in place, in WAL mode, and commits after each embedding batch.'
    state: done
  - id: ac-5
    text: 'docs/fmql-semantic.md says that an interrupted build keeps the batches it has committed.'
    state: done
  - id: ac-6
    text: 'docs/fmql-semantic.md says that the progress bar needs the `progress` extra and a terminal.'
    state: done
  - id: ac-7
    text: 'docs/fmql-semantic.md says that dense retrieval uses L2 distance and scores by its negation, not by cosine similarity.'
    state: done
  - id: ac-8
    text: 'docs/fmql-semantic.md says that sparse-only scores are the negated BM25 score.'
    state: done
  - id: ac-9
    text: 'docs/fmql-semantic.md names the rerank candidate count `reranker_top_n`, or `FMQL_RERANKER_TOP_N`, with its default of 50.'
    state: done
  - id: ac-10
    text: 'docs/fmql-semantic.md lists the tables `meta`, `packets`, `vectors` and `packets_fts`, and names no `packet_vectors` table.'
    state: done
  - id: ac-11
    text: 'docs/fmql-semantic.md says that a row of `packets` shares its id with its rows in `vectors` and `packets_fts`.'
    state: done
  - id: ac-12
    text: 'docs/fmql-semantic.md says that the tests replace LiteLLM''s embedding and rerank calls with fakes.'
    state: done
  - id: ac-13
    text: 'docs/fmql-semantic.md says that there are no live smoke tests, and that CI requires no coverage for this package.'
    state: done
  - id: ac-14
    text: 'docs/fmql-semantic.md says that the missing-model error names `FMQL_EMBEDDING_MODEL`, `--option env=`, `--option model=` and the LiteLLM docs.'
    state: done
  - id: ac-15
    text: 'docs/fmql-semantic.md says that for a query the error also suggests `--option sparse_only=true`.'
    state: done
  - id: ac-16
    text: 'Only docs/fmql-semantic.md changes.'
    state: done
runs:
  - 20261217T234838Z-batch-semantic-docs-0010
---

# Fix docs/fmql-semantic.md where it disagrees with the code

## Goal

docs/fmql-semantic.md differs from the code in its dependencies, options, build, scores, option names, index tables, tests and error message. Fix it.

## Report

- ac-1: "Dependencies" now lists packages/fmql-semantic/pyproject.toml's `fmql>=0.2`, `litellm>=1.40`, `apsw>=3.42` (all SQLite access; no `import sqlite3` in src/fmql_semantic, checked by grep) and `sqlite-vec>=0.1.6`, plus the optional `progress` extra for `tqdm>=4`.
- ac-2: "CLI surface" and the rest of the doc use only real options, checked against packages/fmql/src/fmql/cli/cmd_index.py: `fmql index` `--backend`, `-w/--workspace`, `--out`, `--force`, `--filter`, `--field` (same as `--option fields=a,b`), `-f/--format`, `--option`; `fmql search` `--backend`, `-w/--workspace`, `--index`, `-k`, `-f/--format`, `--option`. The invented flags (`--env`, `--model`, `--api-base`, `--dense-only`, `--rerank`, ...) are gone; settings are `--option` keys from config.py `_BUILD_KEYS`/`_QUERY_KEYS`.
- ac-3: the `--rerank` flag is removed; the doc says there is no option to force reranking on (config.py has no such key; backend.py reranks only when `reranker_model` is set, the query is hybrid and `no_rerank` is unset).
- ac-4: "Build requirements" says the build writes the index in place (no temp file, no rename), in WAL mode, and commits after each embedding batch; the false "atomic temp file + rename" line is gone. Checked: storage/connection.py sets `PRAGMA journal_mode=WAL`; backend.py commits after each `upsert_batch`.
- ac-5: "Build requirements" says an interrupted build keeps the batches it has committed and a re-run skips them by content hash (backend.py hash check; tests/test_build.py partial-failure resume test).
- ac-6: "Build requirements" says the progress bar needs the `progress` extra (`tqdm`) and a terminal (stderr a TTY), else none; matches progress.py (`sys.stderr.isatty()`, `ImportError` falls back to a no-op bar).
- ac-7: "Querying" step 1 and "Score semantics" say dense retrieval uses L2 distance (sqlite-vec's default; the `vec0` table sets no metric) and scores by its negation, not cosine similarity; matches dense.py `-float(distance)`.
- ac-8: "Score semantics" says sparse-only scores are the negated BM25 score; matches sparse.py `-float(s)` over `bm25(packets_fts)`.
- ac-9: the rerank candidate count is named `reranker_top_n` / `FMQL_RERANKER_TOP_N` with default 50 (env-var table, "Querying" step 4 and defaults); was `rerank_top_n`. Matches config.py default 50 and backend.py `fused[: cfg.reranker_top_n]`.
- ac-10: "Index format" lists the four tables `meta`, `packets`, `vectors`, `packets_fts` with the columns from storage/schema.py; `packet_vectors` is gone (`grep -c packet_vectors docs/fmql-semantic.md` gives 0).
- ac-11: "Index format" says a row of `packets` shares its id with its rows in `vectors` and `packets_fts` (their rowid is `packets.id`); matches storage/writer.py and the joins in dense.py/sparse.py (`p.id = v.rowid`, `p.id = f.rowid`).
- ac-12: "Testing" says the tests replace LiteLLM's embedding and rerank calls (`litellm.aembedding`, `litellm.arerank`) with fakes in an autouse fixture; matches tests/conftest.py and tests/fakes/provider.py (the old "registered as custom providers" claim is gone).
- ac-13: "Testing" says there are no live smoke tests (no `FMQL_LIVE_TESTS` gate exists; test_extension_smoke.py runs offline) and that CI measures coverage for this package but requires none (.github/workflows/ci.yml `cov_threshold: "0"` for fmql-semantic); the false ">=90%" target is gone.
- ac-14: "Error handling" says the missing-model error names `FMQL_EMBEDDING_MODEL`, `--option env=path/to/.env`, `--option model=<litellm-model>` and, on a build, links the LiteLLM docs URL; matches config.py's build error text. (The query error in config.py does not link the docs, so the doc says the link is on a build only.)
- ac-15: "Error handling" says that for a query the error also suggests `--option sparse_only=true`; matches config.py's query error text.
- ac-16: task 0014's change is docs/fmql-semantic.md only (`git status --short`: the only other non-spec file changed, packages/fmql-semantic/README.md, is task 0010's). `make format` left all code unchanged.
