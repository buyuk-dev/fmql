---
$schema: wanda-ide/spec/1
id: '0038'
title: 'Print an error, not a traceback, for a missing semantic index'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, semantic]
batch: semantic
ac:
  - id: ac-1
    text: '`fmql search --backend semantic --index <missing file>` exits with code 2 and prints one `error:` line that names the missing file.'
    state: done
  - id: ac-2
    text: 'A test covers it.'
    state: done
runs:
  - 20261218T002737Z-batch-semantic-0006
---

# Print an error, not a traceback, for a missing semantic index

## Goal

A search on a missing semantic index ends in a traceback and exit code 1. Every other error of `fmql search` prints one line and exits with code 2. Do the same here.

## Report

- ac-1: `open_db` now raises `IndexNotFoundError` (`fmql_semantic/errors.py`; an `FmqlError` and still a `FileNotFoundError`), so `fmql search --backend semantic --index <missing>` prints `error: index not found: <path>` and exits with code 2. Recorded in ADR 0023.
- ac-2: `test_search_on_a_missing_index_prints_one_error_line_and_exits_with_code_2` in `packages/fmql-semantic/tests/test_cli.py`. Checked that it fails with the old `FileNotFoundError` and passes now.
