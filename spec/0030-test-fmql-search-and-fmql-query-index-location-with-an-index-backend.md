---
$schema: wanda-ide/spec/1
id: '0030'
title: 'Test fmql search and fmql query --index-location with an index backend'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests, cli]
batch: cli
ac:
  - id: ac-1
    text: '`fmql search --index LOC` passes that location and the `-k` value to the backend.'
    state: done
  - id: ac-2
    text: 'With only `-w`, `fmql search` uses the backend''s default location for that workspace.'
    state: done
  - id: ac-3
    text: 'With neither, `fmql search` exits with code 2 and says to pass `--index` or `--workspace`.'
    state: done
  - id: ac-4
    text: 'The `paths`, `rows` and `json` outputs show the hits the backend returns.'
    state: done
  - id: ac-5
    text: 'A test runs `fmql query` with `--search`, `--index` and `--index-location LOC`, and finds that the backend got `LOC`.'
    state: done
  - id: ac-6
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T002112Z-batch-cli-0005
---

# Test fmql search and fmql query --index-location with an index backend

## Goal

`fmql search` is tested only with the grep backend, which needs no index, and `fmql query --index-location` not at all. Pin how both use an index backend.

## Report

- ac-1: packages/fmql/tests/cli/test_search_cmd.py::test_search_index_passes_location_and_k: `search needle --backend fake-index --index LOC -k 3` makes one query with location LOC and k 3, no default asked.
- ac-2: packages/fmql/tests/cli/test_search_cmd.py::test_search_workspace_uses_the_default_location: with only `-w`, the backend is asked for the default of that workspace root and queried there, with k 10.
- ac-3: packages/fmql/tests/cli/test_search_cmd.py::test_search_index_without_location_or_workspace_exits_2: exit 2, stderr says to pass `--index LOCATION or --workspace`, the backend is not called.
- ac-4: packages/fmql/tests/cli/test_search_cmd.py::test_search_index_paths_output, test_search_index_rows_output (score to 6 places, tab and newline in the snippet turned to spaces) and test_search_index_json_output show the backend's two hits in its order.
- ac-5: packages/fmql/tests/cli/test_query_cmd.py::test_query_search_index_location_reaches_the_backend: `query 'MATCH (t) RETURN t' --search needle --index fake-index --index-location LOC` queries the backend at LOC and prints its hit, b.md.
- ac-6: Only test files change for this task: tests/cli/test_search_cmd.py and tests/cli/test_query_cmd.py (using the `fake_index` fixture of task 0029).
