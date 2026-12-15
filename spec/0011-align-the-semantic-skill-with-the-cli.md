---
id: '0011'
title: Align the semantic skill with the CLI
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'Every `fmql index` example (lines 57, 191 and 207) passes the workspace with `-w`, as in `fmql index -w ./vault --backend semantic`.'
    state: open
  - id: ac-2
    text: 'The `fmql index` flag table (lines 65–76) names no option that `fmql index --help` lacks, and gives the embedding settings as `--option` keys: `model`, `api_base`, `api_key`, `batch_size`, `concurrency`, `max_tokens` and `env`.'
    state: open
  - id: ac-3
    text: 'The `fmql search` flag table (lines 86–98) names no option that `fmql search --help` lacks, gives the retrieval and provider settings as `--option` keys (`dense_only`, `sparse_only`, `no_rerank`, `reranker_model`, `reranker_top_n`, `rerank_required`, `fetch_k`, `model`, `api_base`, `api_key`, `env`), and offers no way to force rerank on, since none exists: a reranker model turns it on.'
    state: open
  - id: ac-4
    text: 'The prose and examples that name `--model` (line 33), `--env` (line 36), `--rerank` (line 125), `--no-rerank` (line 161), and `--dense-only` or `--sparse-only` (lines 111–112, 124, 183 and 213) use the `--option KEY=VALUE` forms, and every `fmql` command in the skill gets past argument parsing (no Typer "No such option" error).'
    state: open
  - id: ac-5
    text: 'The score descriptions (line 16 and lines 108–112) say that dense-only scores are the negated distance in sqlite-vec''s default L2 metric, not cosine similarity, and that sparse-only scores are the negated FTS5 `bm25()` value.'
    state: open
  - id: ac-6
    text: '"Output shape" (line 106) and line 145 say that the semantic backend''s `snippet` is always null.'
    state: open
  - id: ac-7
    text: 'Line 19 names the rerank candidate count by its real names, the `reranker_top_n` option and `FMQL_RERANKER_TOP_N` (default 50), not `rerank_top_n`.'
    state: open
  - id: ac-8
    text: '"Integrating with downstream fmql commands" (line 137) says that `fmql update` reads packet ids on stdin when given a trailing `-` (ADR 0019), and shows a working pipe from `fmql search … --format paths` into it.'
    state: open
  - id: ac-9
    text: 'The sample `fmql list-backends` row (line 44) has the shape the command prints now: `semantic`, `indexed`, the installed version and `fmql_semantic.backend:SemanticBackend`, separated by tabs.'
    state: open
  - id: ac-10
    text: 'Only `packages/fmql-semantic/skills/fmql-semantic/SKILL.md` changes.'
    state: open
---

# Align the semantic skill with the CLI

## Goal

Make `packages/fmql-semantic/skills/fmql-semantic/SKILL.md`, the instructions coding agents follow for semantic search, use options that exist and describe what the backend returns, with no change to the code.

## Notes

Found by the documents stage of onboarding on 2026-12-15 (`.wanda/architecture/documents.md`, "`packages/fmql-semantic/skills/fmql-semantic/SKILL.md`"). An agent following the skill today gets a usage error on almost every semantic command it shows.

- **Positional workspace (ac-1).** `fmql index` has no positional argument (`index_cmd` in `packages/fmql/src/fmql/cli/cmd_index.py`). Run: `.venv/bin/fmql index ./ws --backend semantic` printed `Got unexpected extra argument (./ws)`.
- **Options (ac-2 to ac-4).** `index_cmd` has `--backend`, `--workspace/-w`, `--out`, `--filter`, `--field` (repeatable), `--force`, `--option` (repeatable), `--format/-f`, `--fast`, `--strict`. `search_cmd` has `--backend`, `--workspace/-w`, `--index`, `-k`, `--format/-f`, `--option`, `--fast`, `--strict`. The plugin reads everything else from `--option KEY=VALUE`: the allowed keys are `_BUILD_KEYS` and `_QUERY_KEYS` in `packages/fmql-semantic/src/fmql_semantic/config.py`, and an unknown key is a `ConfigError`. There is no `rerank` key: rerank runs when `reranker_model` (or `FMQL_RERANKER_MODEL`) is set and `no_rerank` is not. `packages/fmql-semantic/README.md` already uses these forms (`--option dense_only=true`, `--option env=path/to/.env`). `.wanda/architecture/design.md` ("How option names vary between commands") notes the same.
- **Scores (ac-5).** `packages/fmql-semantic/src/fmql_semantic/storage/schema.py` creates `vec0(embedding float[{dim}])` with no `distance_metric`, so sqlite-vec uses L2; `dense.py` returns `-float(distance)`. `sparse.py` returns the negated `bm25(packets_fts)`. Hybrid scores are RRF (`fusion.py`, k=60) and reranked scores are the reranker's `relevance_score` (or `score`).
- **Snippet (ac-6).** Nothing in `packages/fmql-semantic/src/fmql_semantic/` sets `snippet`; `SearchHit.snippet` defaults to `None` (`packages/fmql/src/fmql/search/types.py`), so `--format json` prints `"snippet": null`.
- **Rerank count (ac-7).** `Config.reranker_top_n = 50` and `_ENV_MAP` `FMQL_RERANKER_TOP_N` in `config.py`; `backend.py` takes `fused[: cfg.reranker_top_n]`.
- **Stdin into `update` (ac-8).** `update_cmd` in `packages/fmql/src/fmql/cli/cmd_update.py` takes a second positional `-` and narrows MATCH to the ids read on stdin. Run: `fmql search "T2" -w ws --format paths | fmql update 'MATCH (t) SET t.hit = true' - -w ws --dry-run` diffed only the hit.
- **`list-backends` row (ac-9).** Run on this machine: `semantic	indexed	0.1.3	fmql_semantic.backend:SemanticBackend` (`_qualname` in `cmd_index.py` prints the class's own module). The skill shows `0.1.0` and `fmql_semantic:SemanticBackend`.
- Not checked against code, because they are not about it: the cost figures (line 169–170) and provider names.
