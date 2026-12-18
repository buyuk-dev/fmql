---
task: batch-cli-0005
verdict: approve
updated: 2026-12-18
reviews: 2
reviewed: 3279377be4a55d44a53187b826b6b26112febfd2
ac:
  - id: review-1
    text: 'Second fake index backend fixture duplicates the one in test_search.py (packages/fmql/tests/cli/conftest.py:42). What is wrong: The new `fake_index` fixture registers a recording indexed backend "fake-index". It is a superset of the `fake_index` fixture already in packages/fmql/tests/test_search.py:128 ("fake-indexed", with hits, queries and default_asked) and of the inline `_FakeIndexed` at test_search.py:98 (a backend with no default location). The result is two fixtures with the same name, the same shape and different backend names. Why it matters: Two near-identical fakes of the backend protocol have to be kept in step when the protocol changes, and two fixtures named `fake_index` that register different backends confuse anyone reading either test file. CLAUDE.md asks for clean, simple code. What to do: One `fake_index` fixture, in packages/fmql/tests/conftest.py, serves both tests/cli and tests/test_search.py. test_search.py has no fake indexed backend of its own: default_asked becomes a count of `default_location` in `record.calls`, and the no-default case uses `has_default = False`.'
    state: done
    from: review
    checks:
      - introduced
      - simplifies
      - own-code
    class: simplification
    action: fix-now
    round: 1
  - id: review-2
    text: "Query.cypher error still names the removed `fmql cypher` CLI (packages/fmql/src/fmql/query.py:168). What is wrong: The CypherUnsupported message for a query that does not return a single variable says `use fmql.cypher.compile_cypher() or the `fmql cypher` CLI for richer results`. Users see it from the CLI: `fmql subgraph 'MATCH (t) RETURN t.uuid' --follow blocked_by` prints `Error: Query.cypher supports only single-variable RETURN; use fmql.cypher.compile_cypher() or the `fmql cypher` CLI ...`. The same happens for `fmql index --filter` with a projection. Why it matters: `fmql cypher` became part of `fmql query` in 0.3.0, so the message sends users to a command that no longer exists. Task 0033 exists to fix exactly this kind of message, but it fixed only the two in cmd_update.py. What to do: The message names `fmql query` instead of `fmql cypher`, and a test pins it, for example through `fmql subgraph` with a `RETURN t.uuid` seed."
    state: debt
    from: review
    checks: []
    priority: 2
    class: nit
    action: file
    round: 1
  - id: review-3
    text: "FMQL_DEBUG tests reraise one shared exception instance (packages/fmql/tests/cli/test_fmql_debug.py:13). What is wrong: `_ERROR` is a single module-level BackendUnavailableError that the fake backend raises in all four index/search tests, and `_handle_cli_error` reraises it. Each raise extends the same object's `__traceback__`, so it keeps the earlier tests' frames alive and carries them into later tests. Why it matters: State leaks between tests: a failure in a later test shows frames from earlier tests, and the shared object keeps their locals (runners, results, tmp paths) in memory. What to do: Each test gets a fresh exception, for example one built in the `failing_index` fixture and exposed on it. `result.exception` is compared with that fresh instance."
    state: debt
    from: review
    checks:
      - introduced
      - own-code
    priority: 2
    class: nit
    action: file
    round: 1
---

# Review of batch-cli-0005

The reviewer's verdict and findings (ADR 0019), and the items a failed step left (ADR 0132). The builder closes each open one as it does a criterion of the task: `state: done` here, and a line `- <id>: <evidence>` under the Report below. Debt ones need nothing: they are filed as a tech-debt task when the task lands (ADR 0026).

## Report

- review-1: Moved the `fake_index` fixture (backend "fake-index") from tests/cli/conftest.py to tests/conftest.py, and removed both fakes from tests/test_search.py (the fixture and the inline `_FakeIndexed`). test_search.py now counts `default_location` in `record.calls` (`_default_asked`) and uses `has_default = False` for the no-default case. Checked by running the 7 index tests in test_search.py and one or more tests of each CLI file that uses the fixture (index, search, query, option values, FMQL_DEBUG): 19 passed; black and ruff clean on tests.
