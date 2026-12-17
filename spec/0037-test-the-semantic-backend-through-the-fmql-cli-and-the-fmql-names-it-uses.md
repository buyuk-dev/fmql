---
$schema: wanda-ide/spec/1
id: '0037'
title: 'Test the semantic backend through the fmql CLI, and the fmql names it uses'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests, semantic]
batch: semantic
ac:
  - id: ac-1
    text: '`fmql index --backend semantic -w <ws>`, with an embedding model set, writes the index under the workspace''s `.fmql` folder and prints its summary.'
    state: open
  - id: ac-2
    text: '`fmql search --backend semantic` prints document ids, and with `-f json` an id, a score and an empty snippet for each.'
    state: open
  - id: ac-3
    text: '`fmql index --backend semantic` with no model set exits with code 2 and says the model is missing.'
    state: open
  - id: ac-4
    text: 'A search on an index of another format version exits with code 2 and says to rebuild with `--force`.'
    state: open
  - id: ac-5
    text: 'A test finds every name that the plugin imports from fmql in the installed fmql.'
    state: open
  - id: ac-6
    text: 'A test finds that each of the plugin''s errors is an fmql error.'
    state: open
  - id: ac-7
    text: 'Only test files change.'
    state: open
---

# Test the semantic backend through the fmql CLI, and the fmql names it uses

## Goal

The semantic backend is tested only by calling it directly, and nothing checks that the fmql names it imports exist. Pin how the `fmql` command uses it, and those names.

## Notes

Keep these tests in the plugin's own suite, so the core suite never needs the plugin.
