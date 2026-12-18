---
$schema: wanda-ide/spec/2
id: 51
title: Make the Query.cypher error name fmql query, not the removed fmql cypher
status: done
priority: 2
tags:
  - tech-debt
from:
  - 0005-make-the-confirm-prompt-testable-and-test-it-and-the-exit-codes-of-fmql-update
  - 0029-test-fmql-index-when-it-builds-and-when-it-fails
  - 0030-test-fmql-search-and-fmql-query-index-location-with-an-index-backend
  - 0031-test-how-fmql-reads-option-values
  - 0032-test-update-diagnose-subgraph-follow-an-unloadable-backend-and-fmql-debug
  - 0033-fix-the-fmql-error-messages-that-name-things-fmql-no-longer-has
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "Query.cypher error still names the removed `fmql cypher` CLI (packages/fmql/src/fmql/query.py:168). What is wrong: The CypherUnsupported message for a query that does not return a single variable says `use fmql.cypher.compile_cypher() or the `fmql cypher` CLI for richer results`. Users see it from the CLI: `fmql subgraph 'MATCH (t) RETURN t.uuid' --follow blocked_by` prints `Error: Query.cypher supports only single-variable RETURN; use fmql.cypher.compile_cypher() or the `fmql cypher` CLI ...`. The same happens for `fmql index --filter` with a projection. Why it matters: `fmql cypher` became part of `fmql query` in 0.3.0, so the message sends users to a command that no longer exists. Task 0033 exists to fix exactly this kind of message, but it fixed only the two in cmd_update.py. What to do: The message names `fmql query` instead of `fmql cypher`, and a test pins it, for example through `fmql subgraph` with a `RETURN t.uuid` seed."
    state: done
  - id: ac-2
    text: "FMQL_DEBUG tests reraise one shared exception instance (packages/fmql/tests/cli/test_fmql_debug.py:13). What is wrong: `_ERROR` is a single module-level BackendUnavailableError that the fake backend raises in all four index/search tests, and `_handle_cli_error` reraises it. Each raise extends the same object's `__traceback__`, so it keeps the earlier tests' frames alive and carries them into later tests. Why it matters: State leaks between tests: a failure in a later test shows frames from earlier tests, and the shared object keeps their locals (runners, results, tmp paths) in memory. What to do: Each test gets a fresh exception, for example one built in the `failing_index` fixture and exposed on it. `result.exception` is compared with that fresh instance."
    state: done
description: The error sends users to `fmql cypher`, a command that became part of `fmql query` in 0.3.0. The FMQL_DEBUG tests also share one exception, so state leaks between them.
runs:
  - 20261218T004005Z-0051-make-the-query-cypher-error-name-fmql-query-not
---

# Make the Query.cypher error name fmql query, not the removed fmql cypher

## Goal

Pay off the tech debt the review of batch-cli-0005 (0005-make-the-confirm-prompt-testable-and-test-it-and-the-exit-codes-of-fmql-update, 0029-test-fmql-index-when-it-builds-and-when-it-fails, 0030-test-fmql-search-and-fmql-query-index-location-with-an-index-backend, 0031-test-how-fmql-reads-option-values, 0032-test-update-diagnose-subgraph-follow-an-unloadable-backend-and-fmql-debug, 0033-fix-the-fmql-error-messages-that-name-things-fmql-no-longer-has) left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-2 of `reviews/batch-cli-0005.md`; the reviewer answered yes to: none.
- ac-2: review-3 of `reviews/batch-cli-0005.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: `Query.cypher` error in packages/fmql/src/fmql/query.py now says "the `fmql query` CLI". Added `test_subgraph_projection_seed_error_names_fmql_query` in tests/cli/test_subgraph_cmd.py (`fmql subgraph 'MATCH (t) RETURN t.uuid'`, exit 2, message names `fmql query`, not `fmql cypher`). The test fails with the old message and passes with the new one.
- ac-2: tests/cli/test_fmql_debug.py: removed the module-level `_ERROR`; the `failing_index` fixture builds a fresh `BackendUnavailableError` per test and exposes it as `failing_index.error`; the debug test compares `result.exception is failing_index.error`. `pytest tests/cli/test_fmql_debug.py` passes (7 tests).
