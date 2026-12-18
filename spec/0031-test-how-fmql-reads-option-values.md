---
$schema: wanda-ide/spec/1
id: '0031'
title: 'Test how fmql reads --option values'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests, cli]
batch: cli
ac:
  - id: ac-1
    text: 'A quoted value becomes text, `true` and `FALSE` become true and false, and `null` and `none` become empty.'
    state: done
  - id: ac-2
    text: '`42`, `-3` and `1.5` become numbers, and `2024-01-31` becomes a date.'
    state: done
  - id: ac-3
    text: 'Any other value stays text.'
    state: done
  - id: ac-4
    text: '`--option =v` fails and says the key is empty.'
    state: done
  - id: ac-5
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T002112Z-batch-cli-0005
---

# Test how fmql reads --option values

## Goal

Only one `--option` value is tested. Pin how each kind of value is read.

## Report

- ac-1: packages/fmql/tests/cli/test_option_values.py::test_option_value_is_read_as passes each value through `fmql index --option key=...` to the fake backend and checks the value and its type: `"hello world"`, `'true'` and `"42"` become text without quotes, `true`/`FALSE` become True/False, `null`/`none` become None.
- ac-2: The same test: `42` and `-3` become int, `1.5` becomes float, `2024-01-31` becomes `date(2024, 1, 31)`.
- ac-3: The same test: `small`, `yes`, `1.5.2`, `1e3`, `2024-1-31`, `a=b` and the empty value stay text.
- ac-4: packages/fmql/tests/cli/test_option_values.py::test_option_with_empty_key_fails: `--option =v` exits 2 with `error: invalid --option '=v': empty key`, nothing built.
- ac-5: Only test files change for this task: tests/cli/test_option_values.py.
