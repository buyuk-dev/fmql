---
id: '0051'
title: Make the Query.cypher error name fmql query, not the removed fmql cypher
status: todo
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
    state: open
  - id: ac-2
    text: "FMQL_DEBUG tests reraise one shared exception instance (packages/fmql/tests/cli/test_fmql_debug.py:13). What is wrong: `_ERROR` is a single module-level BackendUnavailableError that the fake backend raises in all four index/search tests, and `_handle_cli_error` reraises it. Each raise extends the same object's `__traceback__`, so it keeps the earlier tests' frames alive and carries them into later tests. Why it matters: State leaks between tests: a failure in a later test shows frames from earlier tests, and the shared object keeps their locals (runners, results, tmp paths) in memory. What to do: Each test gets a fresh exception, for example one built in the `failing_index` fixture and exposed on it. `result.exception` is compared with that fresh instance."
    state: open
description: The error sends users to `fmql cypher`, a command that became part of `fmql query` in 0.3.0. The FMQL_DEBUG tests also share one exception, so state leaks between them.
---

# Make the Query.cypher error name fmql query, not the removed fmql cypher

## Goal

Pay off the tech debt the review of batch-cli-0005 (0005-make-the-confirm-prompt-testable-and-test-it-and-the-exit-codes-of-fmql-update, 0029-test-fmql-index-when-it-builds-and-when-it-fails, 0030-test-fmql-search-and-fmql-query-index-location-with-an-index-backend, 0031-test-how-fmql-reads-option-values, 0032-test-update-diagnose-subgraph-follow-an-unloadable-backend-and-fmql-debug, 0033-fix-the-fmql-error-messages-that-name-things-fmql-no-longer-has) left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-2 of `reviews/batch-cli-0005.md`; the reviewer answered yes to: none.
- ac-2: review-3 of `reviews/batch-cli-0005.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.
