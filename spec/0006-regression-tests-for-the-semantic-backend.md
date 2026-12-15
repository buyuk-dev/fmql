---
id: '0006'
title: Regression tests for the semantic backend
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, tests]
ac:
  - id: ac-1
    text: '`packages/fmql-semantic/tests/conftest.py` sets `LITELLM_LOCAL_MODEL_COST_MAP=True` in the environment before `litellm` is first imported, so that running the `fmql-semantic` suite makes no network request (today importing LiteLLM fetches its model price map from `raw.githubusercontent.com`).'
    state: open
  - id: ac-2
    text: 'Tests wrap the fake `litellm.aembedding` in a recorder and assert the arguments of the contract "`semantic` → LiteLLM": `build` first makes one probe call, then calls in batches of `batch_size` with `model`, `input` and the `api_base`/`api_key` given by `--option` or by `FMQL_EMBEDDING_API_BASE`/`FMQL_EMBEDDING_API_KEY` (set with `monkeypatch`, made-up values); `query` passes the same `api_base`/`api_key` with the query text.'
    state: open
  - id: ac-3
    text: 'Tests wrap the fake `litellm.arerank` in a recorder and assert that it receives `model`, `query`, `documents` (the indexed text of the top `reranker_top_n` fused candidates, in fused order) and `top_n`, plus the embedding `api_base`/`api_key` when set and neither key when unset.'
    state: open
  - id: ac-4
    text: 'A test uses a rerank stand-in whose results carry `score` and no `relevance_score`, and asserts that hits are ordered and scored by `score`; a result with neither key is scored `0.0`.'
    state: open
  - id: ac-5
    text: 'Tests of the query options assert: `fetch_k` smaller than `k` caps the hits returned in sparse-only and dense-only modes; `reranker_top_n` caps the documents sent to the reranker, and a reranked query returns at most `reranker_top_n` hits even when `k` is larger (pinned as it behaves now).'
    state: open
  - id: ac-6
    text: 'Tests assert the scores per mode: hybrid scores equal the RRF score (k=60) computed in the test from the dense and sparse ranks; reranked scores equal the fake reranker''s scores; dense-only scores are `-distance` (not above 0, in descending order); sparse-only scores are `-bm25` (above 0, in descending order); and `snippet` is `None` on every hit in every mode.'
    state: open
  - id: ac-7
    text: 'Tests of the contract "`semantic` ↔ disk", opening: after `build`, a separate connection to the index file reads `PRAGMA journal_mode` as `wal`; a writable connection from `fmql_semantic.storage.connection.open_db` reads `PRAGMA synchronous` as `1` (NORMAL); and with `sqlite_vec.load` monkeypatched to raise, a `sparse_only` query on a built index still returns hits while a hybrid query fails.'
    state: open
  - id: ac-8
    text: 'Tests of `fmql_semantic.progress.progress` assert: with a stand-in `sys.stderr` whose `isatty()` is `False`, or with `total=0`, the bar is the no-op; with `isatty()` `True` and tqdm importable, a tqdm bar is made with the given `desc`, unit `pkt` and the stand-in as its file; with tqdm hidden (`monkeypatch.setitem(sys.modules, ''tqdm'', None)`), the no-op bar is used and nothing raises.'
    state: open
  - id: ac-9
    text: 'Tests drive the plugin through the `fmql` CLI with `CliRunner` (`fmql.cli.main.app`): `fmql index --backend semantic -w <ws>` with `FMQL_EMBEDDING_MODEL=fake/embed` writes `<ws>/.fmql/semantic.db` and prints the five text lines; `fmql search <text> --backend semantic -w <ws>` prints packet ids, and `-f json` prints `{"id", "score", "snippet": null}` lines; `fmql index` without a model exits 2 with `error: missing embedding model: …`; and a `format_version` mismatch exits 2 with the `Rebuild with … --force` message.'
    state: open
  - id: ac-10
    text: 'A CLI test pins the known bug that `fmql search <text> --backend semantic --index <missing file>` ends with an uncaught `FileNotFoundError: index not found: <path>` (exit 1, traceback) rather than an `error:` line, with a comment naming the bug: `docs/plugins.md` principle 5 asks for actionable errors, not stack traces.'
    state: open
  - id: ac-11
    text: 'A test pins the contract "`semantic` → `fmql` (core)": every core name the plugin imports exists on the installed `fmql` (`fmql.__version__`; `fmql.packet.Packet` with `id`, `body`, `as_plain`; `fmql.workspace.Workspace` with `root`; `SearchHit`, `IndexStats`, `BackendInfo` in `fmql.search.types`; `BackendUnavailableError`, `IndexVersionError` in `fmql.search.errors`; `ConfigError`, `FmqlError` in `fmql.errors`), and the plugin''s errors subclass `FmqlError`.'
    state: open
  - id: ac-12
    text: 'The new tests are plain `def test_<behaviour>()` functions in `packages/fmql-semantic/tests/` (new files named for what they test, such as `test_litellm_calls.py`, `test_scores.py`, `test_progress.py`, `test_cli.py`, `test_core_contract.py`, or added to `test_storage.py` and `test_query_modes.py`), use the fakes in `tests/fakes/` and the fixtures in `tests/conftest.py`, write only under `tmp_path`, and read no real clock, randomness or network.'
    state: open
  - id: ac-13
    text: '`make test` and `make lint` pass from the repository root, and no file under `packages/fmql-semantic/src/` changed.'
    state: open
---

# Regression tests for the semantic backend

## Goal

Pin the `semantic` backend's untested contracts with LiteLLM, SQLite and the core package, its query options and scores, its progress bar, and its use through the `fmql` CLI, with a suite that makes no network request.

## Notes

- From `.wanda/architecture/tests.md`, "Undercovered components" → `semantic`:
  - "`semantic` → LiteLLM": `api_base`/`api_key` passed to `litellm.aembedding` and reused for `litellm.arerank` (no test checks the fakes' arguments); a rerank result's `score` when `relevance_score` is absent (the fake always returns `relevance_score`);
  - the query options `fetch_k` and `reranker_top_n`;
  - the score values per mode, and `snippet` always `None`;
  - "`semantic` ↔ disk", opening: `PRAGMA journal_mode=WAL` and `synchronous=NORMAL` on writable connections; sqlite-vec not loaded on a sparse-only query;
  - `progress.py`;
  - `fmql index --backend semantic` and `fmql search --backend semantic`: the plugin is only ever called directly;
  - "`semantic` → `fmql` (core)": compatibility with the declared `fmql>=0.2`.
- Why ac-1 comes first: `.wanda/architecture/infrastructure.md` ("LiteLLM's model price map") found that importing LiteLLM 1.83.0 makes an HTTP GET for `model_prices_and_context_window.json` (5-second timeout, falling back to a bundled copy), and that the autouse `patch_litellm` fixture in `tests/conftest.py` imports it before every test. `LITELLM_LOCAL_MODEL_COST_MAP=True` skips the fetch; nothing sets it today. It must be set before the first import (at the top of the conftest), not inside a fixture that runs after.
- Where the code is (`packages/fmql-semantic/src/fmql_semantic/`):
  - `backend.py`: `query` (around line 100); `fetch_k = cfg.fetch_k or max(k * 4, 50)`; dense-only and sparse-only return `hits[:k]`; hybrid fuses with `reciprocal_rank_fusion`; `_apply_rerank` (around line 243) sends only `fused[: cfg.reranker_top_n]` to the reranker and returns only those, so a reranked query returns at most `reranker_top_n` hits. Embedding calls pass `api_base=cfg.embedding_api_base, api_key=cfg.embedding_api_key` (lines 186, 205, 235).
  - `reranker.py`: adds `api_base`/`api_key` only when set (lines 49–52); reads `r.get("relevance_score", r.get("score", 0.0))` (line 60).
  - `storage/connection.py`: `open_db(path, readonly=False, load_vec=True)` sets the two PRAGMAs on writable connections; `_load_sqlite_vec` imports `sqlite_vec` and calls `sqlite_vec.load(conn)`; `backend.query` opens with `load_vec=not cfg.sparse_only` (line 113).
  - `progress.py`: `progress(total, *, desc="")` uses tqdm only when `total > 0 and sys.stderr.isatty()`; `backend.py` line 214 calls it with `desc="embedding"`. tqdm is installed in the local environment (it also comes in through LiteLLM's dependencies); guard the tqdm-present test with `pytest.importorskip("tqdm")`.
  - A missing index file: `open_db(readonly=True)` raises `FileNotFoundError(f"index not found: {p}")`, which is not an `FmqlError`, so the CLI prints a traceback and exits 1 (`.wanda/architecture/design.md`, "Other messages" → "Tracebacks"). That is the known bug ac-10 pins.
- Fakes and fixtures (`packages/fmql-semantic/tests/`): `fakes/provider.py` (`fake_aembedding`, `fake_arerank`, `FailingEmbedder`, `FailingReranker`), `fakes/hashing.py` (deterministic 8-dimension vectors), `conftest.py` (`patch_litellm` autouse, `tmp_location`, `ws_root`, `embed_model_env`). A recorder can wrap the fakes and be set with `monkeypatch.setattr(litellm, "aembedding", recorder)` inside the test.
- The plugin is registered in the `fmql.search_index` entry-point group of the installed package, so `fmql index --backend semantic` through `CliRunner` finds it in this suite's environment. Keep these tests in `packages/fmql-semantic/tests/`: the core suite must not depend on the plugin.
- Never put a real key or provider URL in a test; use made-up values such as `api_key="test-key"`.

## Decisions

- [ ] How the declared `fmql>=0.2` (`packages/fmql-semantic/pyproject.toml`) is backed, given that the suite only ever runs against the workspace copy (0.3.0) and that installing an older `fmql` from PyPI needs the network: (a) raise the floor to the oldest `fmql` the suite runs against; (b) add a CI-only job that installs the oldest allowed `fmql` and runs this suite, outside `make test`; or (c) leave it untested and rely on ac-11. Recommended: (a), which needs no network and makes the declaration true; it is a packaging change and goes in the plugin's `CHANGELOG.md`.
