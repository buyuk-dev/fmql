---
$schema: wanda-ide/spec/1
id: '0032'
title: 'Test fmql update --diagnose, subgraph with several --follow, an unloadable backend and FMQL_DEBUG'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests, cli]
batch: cli
ac:
  - id: ac-1
    text: '`fmql update --diagnose` on a field with references that resolve to nothing prints a warning for them.'
    state: done
  - id: ac-2
    text: 'The same command without `--diagnose` prints no warning.'
    state: done
  - id: ac-3
    text: '`fmql subgraph` with `--follow` given twice returns the edges of both fields in one result.'
    state: done
  - id: ac-4
    text: 'A backend that fails as it starts shows in `fmql list-backends --format json` as not loaded, with its error.'
    state: done
  - id: ac-5
    text: 'The text output shows the same backend as unloadable, with its error and where it comes from.'
    state: done
  - id: ac-6
    text: 'With `FMQL_DEBUG` set, a failing `fmql index` or `fmql search` raises its error instead of printing it.'
    state: done
  - id: ac-7
    text: 'Without it, they print the error and exit with code 2.'
    state: done
  - id: ac-8
    text: '`fmql query` behaves the same with or without `FMQL_DEBUG`.'
    state: done
  - id: ac-9
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T002112Z-batch-cli-0005
---

# Test fmql update --diagnose, subgraph with several --follow, an unloadable backend and FMQL_DEBUG

## Goal

Four smaller behaviours of the `fmql` command have no test. Pin each as it is today.

## Report

- ac-1: packages/fmql/tests/cli/test_update_cmd.py::test_update_diagnose_warns_of_unresolved_references: `blocked_by` holds uuids the default path resolver cannot resolve; `update --yes --diagnose` prints one `warning:` line naming `blocked_by`.
- ac-2: packages/fmql/tests/cli/test_update_cmd.py::test_update_without_diagnose_prints_no_warning: the same command without `--diagnose` prints no `warning:`.
- ac-3: packages/fmql/tests/cli/test_subgraph_cmd.py::test_subgraph_follow_twice_returns_the_edges_of_both_fields: `--follow blocked_by --follow parent` gives nodes a, b, c and the edges a→b blocked_by, a→c parent and b→c parent in one result.
- ac-4: packages/fmql/tests/cli/test_index_cmd.py::test_list_backends_json_shows_a_backend_that_fails_to_start: a backend whose constructor raises shows as `loaded: false` with `error: RuntimeError: model weights not found` and its class.
- ac-5: packages/fmql/tests/cli/test_index_cmd.py::test_list_backends_text_shows_a_backend_that_fails_to_start: the line is the name, `(unloadable: RuntimeError: model weights not found)` and its `module:Class`.
- ac-6: packages/fmql/tests/cli/test_fmql_debug.py::test_with_fmql_debug_the_error_is_raised[index|search]: with `FMQL_DEBUG=1`, a failing build or query raises the backend's own error (`result.exception is` it) and prints no `error:` line.
- ac-7: packages/fmql/tests/cli/test_fmql_debug.py::test_without_fmql_debug_the_error_is_printed[index|search]: without it, exit 2 and stderr `error: embedding model is not installed`.
- ac-8: packages/fmql/tests/cli/test_fmql_debug.py::test_query_is_the_same_with_or_without_fmql_debug: a query that succeeds (exit 0), a bad query and an unknown search backend (exit 2) give the same exit code, stdout and stderr with and without `FMQL_DEBUG`.
- ac-9: Only test files change for this task: tests/cli/test_update_cmd.py, test_subgraph_cmd.py, test_index_cmd.py and the new test_fmql_debug.py.
