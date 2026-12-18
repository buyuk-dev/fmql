---
$schema: wanda-ide/spec/1
id: '0037'
title: 'Test the semantic backend through the fmql CLI, and the fmql names it uses'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests, semantic]
batch: semantic
ac:
  - id: ac-1
    text: '`fmql index --backend semantic -w <ws>`, with an embedding model set, writes the index under the workspace''s `.fmql` folder and prints its summary.'
    state: done
  - id: ac-2
    text: '`fmql search --backend semantic` prints document ids, and with `-f json` an id, a score and an empty snippet for each.'
    state: done
  - id: ac-3
    text: '`fmql index --backend semantic` with no model set exits with code 2 and says the model is missing.'
    state: done
  - id: ac-4
    text: 'A search on an index of another format version exits with code 2 and says to rebuild with `--force`.'
    state: done
  - id: ac-5
    text: 'A test finds every name that the plugin imports from fmql in the installed fmql.'
    state: done
  - id: ac-6
    text: 'A test finds that each of the plugin''s errors is an fmql error.'
    state: done
  - id: ac-7
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T002737Z-batch-semantic-0006
---

# Test the semantic backend through the fmql CLI, and the fmql names it uses

## Goal

The semantic backend is tested only by calling it directly, and nothing checks that the fmql names it imports exist. Pin how the `fmql` command uses it, and those names.

## Notes

Keep these tests in the plugin's own suite, so the core suite never needs the plugin.

## Report

In `packages/fmql-semantic/tests/test_cli.py` and `test_fmql_names.py`, run with pytest through `typer.testing.CliRunner`; all pass.

- ac-1: `test_index_writes_the_index_under_the_workspace_and_prints_its_summary`.
- ac-2: `test_search_prints_document_ids` and `test_search_json_prints_an_id_a_score_and_an_empty_snippet_per_hit`.
- ac-3: `test_index_without_a_model_exits_with_code_2_and_says_it_is_missing`.
- ac-4: `test_search_on_an_index_of_another_format_version_says_to_rebuild`.
- ac-5: `test_every_name_the_plugin_imports_from_fmql_exists_in_the_installed_fmql` (scans the plugin's source with `ast`).
- ac-6: `test_every_error_the_plugin_raises_is_an_fmql_error` (scans `raise` statements with `ast`).
- ac-7: Only test files changed for this task.
