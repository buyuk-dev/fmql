---
$schema: wanda-ide/spec/1
id: '0003'
title: 'Test renaming and toggling fields through a query, and confirming the edit'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests]
batch: query
ac:
  - id: ac-1
    text: 'A test renames a field through a query and finds the key renamed in each matching file, with its value kept.'
    state: done
  - id: ac-2
    text: 'A test toggles a true-or-false field through a query and finds it flipped in each matching file.'
    state: done
  - id: ac-3
    text: 'Renaming a field that a file does not have leaves that file unchanged.'
    state: done
  - id: ac-4
    text: 'Renaming a field onto a key that the file already has is an error for that file, and the file stays unchanged.'
    state: done
  - id: ac-5
    text: 'Toggling a field that is missing, or is not true or false, is an error for that file, and the file stays unchanged.'
    state: done
  - id: ac-6
    text: 'Applying a plan that must be confirmed, with no confirm function given, asks once through the CLI prompt.'
    state: done
  - id: ac-7
    text: 'A yes writes the files, and a no leaves them unchanged and reports the apply as aborted.'
    state: done
  - id: ac-8
    text: 'Applying with a preview output writes the preview there before it asks.'
    state: done
  - id: ac-9
    text: 'A plan with no changes shows no preview and does not ask.'
    state: done
  - id: ac-10
    text: 'No test opens the terminal.'
    state: done
  - id: ac-11
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T000908Z-batch-query-0003
---

# Test renaming and toggling fields through a query, and confirming the edit

## Goal

Renaming and toggling a field are tested one layer down, never through a query, and confirming an edit is tested only with a confirm function passed in. Pin both as they behave today.

## Notes

The real prompt reads the terminal, so a test that reaches it waits for input. Replace it in every test.

## Report

- ac-1: `packages/fmql/tests/test_query_edits.py::test_rename_through_query_renames_key_and_keeps_value` renames `owner` to `assignee` through `Query(ws).where(status="open").rename(...)`, reads the files back from disk, and finds the key renamed with its value kept in both matching files, and the file that does not match unchanged. Ran by node id with `uv run pytest` (40 cases passed).
- ac-2: `test_query_edits.py::test_toggle_through_query_flips_bool_in_each_match` toggles `done` through `Query(ws).where(status="open").toggle("done")` and finds it flipped on disk in both matching files (false to true, true to false), and the file that does not match unchanged. Ran by node id with `uv run pytest` (40 cases passed).
- ac-3: `test_query_edits.py::test_rename_absent_field_leaves_file_unchanged`: the file without the field is reported as skipped, not as an error, and its text on disk is byte for byte the same. Ran by node id with `uv run pytest` (40 cases passed).
- ac-4: `test_query_edits.py::test_rename_onto_existing_key_is_error_and_file_unchanged`: the file that already has the target key is reported as `("b.md", "rename target already exists: assignee")` and its text is unchanged, while the other file is written. Ran by node id with `uv run pytest` (40 cases passed).
- ac-5: `test_query_edits.py::test_toggle_missing_or_non_bool_is_error_and_file_unchanged`, run for a missing field and for a string, an int and a null, pins each error message for that file and finds its text unchanged, while the file with a true-or-false value is written. Ran by node id with `uv run pytest` (40 cases passed).
- ac-6: `test_query_edits.py::test_apply_without_confirm_fn_asks_once_through_cli_prompt` calls `apply()` with no `confirm_fn` and finds the stand-in for `fmql.cli._run.confirm_prompt` called once, with the default message. Ran by node id with `uv run pytest` (40 cases passed).
- ac-7: `test_query_edits.py::test_apply_yes_writes_files` (prompt answers yes: both files written, `aborted` false) and `test_apply_no_leaves_files_unchanged_and_aborts` (prompt answers no: `aborted` true, nothing written, every file's text unchanged). Ran by node id with `uv run pytest` (40 cases passed).
- ac-8: `test_query_edits.py::test_apply_writes_preview_before_it_asks`: `preview_out` records the text it gets and how many times the prompt had been asked by then; it gets the plan's preview once, with no prompt asked yet, and the prompt is asked once after. Ran by node id with `uv run pytest` (40 cases passed).
- ac-9: `test_query_edits.py::test_apply_with_no_changes_shows_no_preview_and_does_not_ask`: renaming a field no file has gives a plan with no changes; `preview_out` gets nothing, the prompt is not asked, and every file is reported as skipped. Ran by node id with `uv run pytest` (40 cases passed).
- ac-10: An autouse fixture in `test_query_edits.py` replaces `fmql.cli._run.confirm_prompt` (the only code in `EditPlan.apply` that opens `/dev/tty`) with a stand-in in every test of the file, and each test that applies a plan either passes `confirm=False` or answers through that stand-in. The 40 cases ran without waiting for input.
- ac-11: `git status` shows only `packages/fmql/tests/test_query_edits.py` (new) for this task, besides this task file.
