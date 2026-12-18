---
$schema: wanda-ide/spec/1
id: '0019'
title: 'Add opt-in live tests of the semantic backend against a real embedding model'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: ['0006', '0010', '0014', '0043']
tags: [onboarding, tests, semantic]
ac:
  - id: ac-1
    text: 'The live tests run only when `FMQL_LIVE_TESTS=1` is set and an embedding model is configured; otherwise each is skipped and says what is missing.'
    state: done
  - id: ac-2
    text: 'The live tests reach the real model, and every other test still uses the fakes.'
    state: done
  - id: ac-3
    text: 'A live test indexes a small workspace of documents on clearly different topics with `fmql index --backend semantic`, and finds that it exits with code 0 and stores a vector size above 0.'
    state: done
  - id: ac-4
    text: 'A hybrid search and a dense-only search for text close to one document both return that document first.'
    state: done
  - id: ac-5
    text: '`make test-live` runs the live tests from the repository root, and `make help` lists it.'
    state: done
  - id: ac-6
    text: 'An `.env.example` in the semantic package lists, with empty values, the variables the live tests read.'
    state: done
  - id: ac-7
    text: '`make test` and CI never call a provider.'
    state: done
  - id: ac-8
    text: 'The Testing section of docs/fmql-semantic.md says how to run the live tests and what they need.'
    state: done
  - id: ac-9
    text: 'The semantic README says the same, briefly.'
    state: done
runs:
  - 20261218T004005Z-0019-add-opt-in-live-tests-of-the-semantic-backend-against-a-real-embedding-model
---

# Add opt-in live tests of the semantic backend against a real embedding model

## Goal

The semantic backend is only ever tested against fakes, so nothing checks it against a real model. Add tests a person can run on demand, once a model is set up.

## Notes

The repository must hold no key, no real provider URL and no model output. An Ollama server runs on this machine, with no embedding model yet; a person adds one once with `ollama pull nomic-embed-text`.

## Decisions

- [x] The live runs use the local Ollama embedding model `nomic-embed-text`, so they need no key and cost nothing.

## Report

- ac-1: `packages/fmql-semantic/tests_live/conftest.py` has an autouse fixture that adds the non-empty values of the package's git-ignored `.env` to the environment (an environment variable wins) and calls `pytest.skip` naming what is missing unless `FMQL_LIVE_TESTS=1` and `FMQL_EMBEDDING_MODEL` are set. Checked with `make test-live`: with neither set, all 3 tests skip with "live test needs FMQL_LIVE_TESTS=1 and an embedding model in FMQL_EMBEDDING_MODEL (e.g. ollama/nomic-embed-text), in the environment or in …/packages/fmql-semantic/.env"; with only one set, the reason names only the other; with both set (in the environment, or only in a temporary `.env`), 3 passed.
- ac-2: The live tests sit in `packages/fmql-semantic/tests_live/`, outside `tests/`, so `tests/conftest.py` and its autouse `patch_litellm` fixture (unchanged) never apply to them, and every test under `tests/` still gets the fakes. Run with `FMQL_LIVE_TESTS=1 FMQL_EMBEDDING_MODEL=ollama/nomic-embed-text make test-live` against the local Ollama `nomic-embed-text`: 3 passed, and the index they build stores `embedding_dim` 768 (the fake's is 8). ADR docs/decisions/0027-live-semantic-tests-sit-outside-the-default-test-run.md.
- ac-3: `tests_live/test_live_semantic.py::test_index_exits_with_code_0_and_stores_a_vector_size_above_0` writes four notes on clearly different topics (sourdough bread, black holes, tax returns, football), runs `fmql index --backend semantic -w <ws>` through the fmql CLI app, asserts exit code 0 and `int(SemanticBackend().info(...).metadata["embedding_dim"]) > 0`. Passed against Ollama `nomic-embed-text` (dim 768).
- ac-4: `tests_live/test_live_semantic.py::test_search_returns_the_closest_document_first[hybrid]` and `[dense-only]` (`--option dense_only=true`) search for "a dead star whose pull is so strong that light cannot get out" with `-f json` and assert the first id is `black-holes.md`. Both passed against Ollama; rankings seen: hybrid black-holes, tax, baking, football; dense-only black-holes, football, tax, baking.
- ac-5: Makefile gains a `test-live` target (`cd packages/fmql-semantic && uv run pytest tests_live -rs`, in `.PHONY`) and a `make help` line for it; `tests_live` is added to `PKG_PATHS` for format and lint. Checked: `make help` lists `test-live`, and `make test-live` from the repository root ran the 3 tests (3 passed / 3 skipped as in ac-1).
- ac-6: `packages/fmql-semantic/.env.example` lists `FMQL_LIVE_TESTS=`, `FMQL_EMBEDDING_MODEL=`, `FMQL_EMBEDDING_API_BASE=` and `FMQL_EMBEDDING_API_KEY=`, all empty, with comments; no key or provider URL. `git status` showed a temporary `packages/fmql-semantic/.env` as ignored (root `.gitignore` has `.env`), and `.env.example` as tracked.
- ac-7: `make test` and CI run a plain `pytest` in each package, whose `testpaths` is `["tests"]`; the live tests are in `tests_live`, so they are never collected, and every test in `tests/` uses the fakes. Checked: `FMQL_LIVE_TESTS=1 FMQL_EMBEDDING_MODEL=ollama/nomic-embed-text uv run pytest --collect-only -q` in packages/fmql-semantic lists 0 items from `tests_live`. Makefile `test` and `.github/workflows/ci.yml` are unchanged.
- ac-8: docs/fmql-semantic.md, Testing: the line "There are no live smoke tests" is replaced by a "Live tests" subsection: what they check, why `make test` and CI never collect them (link to ADR 0027), the `FMQL_LIVE_TESTS=1` and `FMQL_EMBEDDING_MODEL` gate and skip reason, the environment-then-`.env` settings and `.env.example`, `ollama pull nomic-embed-text`, and `FMQL_LIVE_TESTS=1 FMQL_EMBEDDING_MODEL=ollama/nomic-embed-text make test-live` from the repository root.
- ac-9: packages/fmql-semantic/README.md gains a short "Testing" section: fakes in the default tests, the opt-in live tests in `tests_live/`, the two variables from the environment or a `.env` copied from `.env.example`, the skip without them, and the `ollama pull` and `make test-live` commands.
