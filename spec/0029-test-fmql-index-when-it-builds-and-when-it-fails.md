---
$schema: wanda-ide/spec/1
id: '0029'
title: 'Test fmql index, when it builds and when it fails'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests, cli]
batch: cli
ac:
  - id: ac-1
    text: 'With a fake index backend, a test finds that `fmql index` asks for the default location only when there is no `--out`, then reads the location, then builds.'
    state: done
  - id: ac-2
    text: 'The backend gets the documents that `--filter` picks, or all of them, sorted by id.'
    state: done
  - id: ac-3
    text: '`--field`, `--force` and `--option` reach the backend as its options.'
    state: done
  - id: ac-4
    text: 'The text output gives the counts, the time taken and the location, and `--format json` gives the same fields as JSON.'
    state: done
  - id: ac-5
    text: '`fmql index` with no `--out`, on a backend that has no default location, exits with code 2 and says to pass `--out`.'
    state: done
  - id: ac-6
    text: 'A backend that refuses the location, or fails to build, makes `fmql index` exit with code 2 and print its error.'
    state: done
  - id: ac-7
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T002112Z-batch-cli-0005
---

# Test fmql index, when it builds and when it fails

## Goal

Only an unknown backend and a scan backend are tested on `fmql index`. Pin a successful build, with its options and both outputs, and the other errors.

## Notes

A fake backend that reports a fixed time keeps the output free of the clock. When `--option fields=...` and `--field` are both given, the option wins; pin it as it is.

## Report

- ac-1: The `fake_index` fixture (packages/fmql/tests/cli/conftest.py) registers an indexed backend that records its calls in order. packages/fmql/tests/cli/test_index_cmd.py::test_index_with_out_reads_that_location_then_builds finds `parse_location LOC`, `build LOC` and no default asked; test_index_without_out_asks_for_the_default_location finds `default_location` (workspace root), then `parse_location` and `build` with the default.
- ac-2: packages/fmql/tests/cli/test_index_cmd.py::test_index_builds_every_document_sorted_by_id (files written c, a, b; build gets a.md, b.md, c.md) and test_index_builds_the_documents_the_filter_picks (`--filter` on `status = "open"` gives a.md, c.md).
- ac-3: packages/fmql/tests/cli/test_index_cmd.py::test_index_passes_field_force_and_option_as_options (`{model: small, batch: 8, fields: [title, body], force: true}`), test_index_passes_no_options_by_default (`{}`), and test_index_option_wins_over_field_and_force, which pins that `--option fields=`/`force=` win over `--field`/`--force`.
- ac-4: packages/fmql/tests/cli/test_index_cmd.py::test_index_text_output pins the five lines (indexed 3, skipped 1, removed 2, `elapsed 0.250s`, `location LOC`) and test_index_json_output the same fields as JSON; the fake reports a fixed 0.25 s, so neither depends on the clock.
- ac-5: packages/fmql/tests/cli/test_index_cmd.py::test_index_without_out_or_default_location_exits_2: exit 2, stderr `error: backend 'fake-index' has no default location; pass --out explicitly`, nothing built.
- ac-6: packages/fmql/tests/cli/test_index_cmd.py::test_index_backend_failure_exits_2_with_its_error, run for a `parse_location` that raises ValueError and a `build` that raises BackendUnavailableError: exit 2, stderr `error: <its message>`, no stdout.
- ac-7: Only test files change for this task: tests/cli/test_index_cmd.py and the `fake_index` fixture in tests/cli/conftest.py.
