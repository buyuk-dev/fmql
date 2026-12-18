---
$schema: wanda-ide/spec/2
id: 54
title: Live search tests show the index CLI output when indexing fails
status: done
priority: 3
tags:
  - tech-debt
from: 0019-add-opt-in-live-tests-of-the-semantic-backend-against-a-real-embedding-model
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "Search tests drop the index output on failure (packages/fmql-semantic/tests_live/test_live_semantic.py:66). What is wrong: test_search_returns_the_closest_document_first indexes with `assert _index(ws).exit_code == 0` and no message, unlike the index test, which passes `result.output`. If the model can't be reached (Ollama not running, model not pulled, wrong key), both search tests fail with a bare `assert 2 == 0`. Why it matters: These tests exist for a person checking a real setup, and failed setup is the most likely failure. Two of the three failures then hide the provider error the CLI printed. What to do: The index step in the search test asserts its exit code with the CLI output as the failure message, as the index test does, so every live failure shows the provider error."
    state: done
  - id: ac-2
    text: "Live runs show a LiteLLM warning the backend silences (packages/fmql-semantic/tests_live/conftest.py:42). What is wrong: Each live test reports `RuntimeWarning: coroutine 'Logging.async_success_handler' was never awaited` in the pytest summary (3 warnings on a passing `make test-live`). embeddings.py filters this one message for real CLI runs, but pytest resets warning filters per test, so it comes back in the live tests. Why it matters: The live tests are the one place a person checks the backend against reality. A passing run that prints an un-awaited-coroutine warning reads like a backend bug, and real warnings get lost in the noise. What to do: The live tests ignore that one LiteLLM message, for example with a `filterwarnings` mark or ini line limited to it, so a passing `make test-live` prints no warnings from it."
    state: done
  - id: ac-3
    text: "WORKSPACE.md does not list tests_live (WORKSPACE.md:23). What is wrong: The workspace structure lists `packages/fmql-semantic/tests/` as the plugin tests but not the new `packages/fmql-semantic/tests_live/` folder, which holds the opt-in live tests that `make test` never collects. Why it matters: WORKSPACE.md is the map agents and reviewers are given. Without the folder on it, a later change may miss the live tests or add a test to the wrong folder, where it would get no fakes or, in `tests/`, never reach the real model. What to do: WORKSPACE.md's structure lists `packages/fmql-semantic/tests_live/` with a few words: opt-in live tests against a real embedding model, run by `make test-live`, not by `make test`."
    state: done
  - id: ac-4
    text: "README Development section omits make test-live (packages/fmql/README.md:776). What is wrong: The Development section (also the root README, a symlink to this file) lists the Makefile targets `test`, `lint`, `cov` and `format`, but not the new `test-live` target. Why it matters: That list is where a contributor reading the repository's front page looks for the make targets. Without the entry, the opt-in live tests can only be found through `make help` or the semantic docs. What to do: The Development block lists `make test-live` with a short comment saying it runs the opt-in semantic live tests and pointing to docs/fmql-semantic.md for what they need."
    state: done
description: When the model is unreachable, both live search tests fail with a bare exit-code assert that hides the provider error. The index test already reports it.
batch: debt-tooling
runs:
  - 20261218T193309Z-batch-debt-tooling-0054
---

# Live search tests show the index CLI output when indexing fails

## Goal

Pay off the tech debt the review of 0019-add-opt-in-live-tests-of-the-semantic-backend-against-a-real-embedding-model left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-1 of `reviews/0019.md`; the reviewer answered yes to: introduced, own-code.
- ac-2: review-2 of `reviews/0019.md`; the reviewer answered yes to: introduced, own-code.
- ac-3: review-3 of `reviews/0019.md`; the reviewer answered yes to: introduced.
- ac-4: review-4 of `reviews/0019.md`; the reviewer answered yes to: introduced.
- Filed by the harness, when the task landed.

## Report

- ac-1: test_search_returns_the_closest_document_first now keeps the index result and asserts `indexed.exit_code == 0, indexed.output` (packages/fmql-semantic/tests_live/test_live_semantic.py), like the index test. Checked with `FMQL_LIVE_TESTS=1 FMQL_EMBEDDING_MODEL=ollama/no-such-model uv run pytest tests_live -rs`: on the old file both search tests failed with a bare `assert 2 == 0`; now all three failures show `error: embedding call failed (APIConnectionError): ... OllamaException - Client error '404 Not Found'`.
- ac-2: test_live_semantic.py sets `pytestmark = pytest.mark.filterwarnings("ignore:coroutine 'Logging\.async_success_handler' was never awaited:RuntimeWarning")`, limited to that one message, with a comment on why. Checked against a real Ollama model (`FMQL_LIVE_TESTS=1 FMQL_EMBEDDING_MODEL=ollama/nomic-embed-text`, what `make test-live` runs): the old file gave `3 passed, 3 warnings` (the LiteLLM coroutine warning); now `3 passed` with no warnings summary.
- ac-3: WORKSPACE.md lists `packages/fmql-semantic/tests_live/` under the plugin: opt-in live tests against a real embedding model, run by `make test-live`, not by `make test`.
- ac-4: The Development block of packages/fmql/README.md (the root README is a symlink to it) lists `make test-live` with the comment "opt-in semantic live tests against a real embedding model; what they need: docs/fmql-semantic.md (Live tests)"; the block's comments are realigned to one column.
