---
id: 0027
title: The live semantic tests sit outside the default test run
status: accepted
date: 2026-12-18
context_task: 0019
---

## Context

Task 0019 adds tests that run the semantic backend against a real embedding model. They must run only on request (`FMQL_LIVE_TESTS=1` and a configured model), must reach the real model, and `make test` and CI must never call a provider, even on a machine where both variables are set.

The package's other tests live in `packages/fmql-semantic/tests/`, whose `conftest.py` replaces `litellm.aembedding` and `litellm.arerank` with fakes in an autouse fixture. Two ways to place the live tests:

- In `tests/live/`, marked `live`. The fakes fixture would have to step aside for them (an override, or a check of the marker), and the default run would have to deselect them (`-m "not live"` in `addopts`), so keeping the provider out of `make test` would rest on a marker filter that any `-m` on the command line replaces.
- In a sibling directory, `packages/fmql-semantic/tests_live/`, with its own `conftest.py`.

## Decision

The live tests sit in `packages/fmql-semantic/tests_live/`. The package's `testpaths` stays `["tests"]`, so a plain `pytest` (what `make test` and CI run) never collects them, and `tests/conftest.py`, not being on their path, never patches their LiteLLM calls. `make test-live` runs `pytest tests_live -rs`.

Their `conftest.py` has one autouse fixture: it adds the non-empty values of the package's git-ignored `.env` to the environment, keeping any variable already set there, and skips the test, naming what is missing, unless `FMQL_LIVE_TESTS=1` and `FMQL_EMBEDDING_MODEL` are set. `packages/fmql-semantic/.env.example` lists the variables with empty values.

## Consequences

- Keeping the provider out of `make test` and CI is a fact of the layout, not of a filter; the `FMQL_LIVE_TESTS` gate is a second guard for anyone who runs `tests_live` by hand.
- `make lint` and `make format` name `tests_live` in `PKG_PATHS`. CI's lint step names only `src` and `tests` for each package, so it does not lint the live tests.
- A test placed in `tests_live` gets no fakes and no `tests/` fixtures; one that needs them belongs in `tests/`.
