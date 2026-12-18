---
$schema: wanda-ide/spec/1
id: '0033'
title: 'Fix the fmql error messages that name things fmql no longer has'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, cli]
batch: cli
ac:
  - id: ac-1
    text: '`fmql update` with a query that has no SET or REMOVE says to use `fmql query` for read-only queries.'
    state: done
  - id: ac-2
    text: '`fmql update` with a query that has RETURN or ORDER BY says to use `fmql query` for projections.'
    state: done
  - id: ac-3
    text: 'An `--option` value that starts with `[` or `{` is refused with a message that says to quote it, and names no `:=`.'
    state: done
  - id: ac-4
    text: 'A test covers each of these messages.'
    state: done
runs:
  - 20261218T002112Z-batch-cli-0005
---

# Fix the fmql error messages that name things fmql no longer has

## Goal

Two messages of `fmql update` name `fmql cypher`, which became part of `fmql query` in 0.3.0, and the `--option` error names a `:=` syntax that no option accepts. Fix all three.

## Report

- ac-1: packages/fmql/src/fmql/cli/cmd_update.py now says `update requires a SET or REMOVE clause; use 'fmql query' for read-only queries`; tests/cli/test_update_cmd.py::test_update_without_set_or_remove_errors pins the whole stderr line.
- ac-2: cmd_update.py now says `update does not support RETURN or ORDER BY; use 'fmql query' for projections`; tests/cli/test_update_cmd.py::test_update_with_return_errors pins it for `RETURN t` and `RETURN t ORDER BY t.id`.
- ac-3: packages/fmql/src/fmql/cli/_coerce.py now says `list/dict-shaped value '[1, 2]' is not supported; quote it to pass it as a string`; tests/cli/test_option_values.py::test_option_list_or_dict_value_says_to_quote_it pins it for `[1, 2]` and `{"a": 1}`, exit 2, and that no `:=` appears.
- ac-4: The three tests above cover each message. With only cmd_update.py and _coerce.py reverted, all five cases fail; with the fix they pass.
