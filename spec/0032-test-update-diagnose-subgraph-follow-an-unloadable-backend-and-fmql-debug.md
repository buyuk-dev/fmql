---
$schema: wanda-ide/spec/1
id: '0032'
title: 'Test fmql update --diagnose, subgraph with several --follow, an unloadable backend and FMQL_DEBUG'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests, cli]
batch: cli
ac:
  - id: ac-1
    text: '`fmql update --diagnose` on a field with references that resolve to nothing prints a warning for them.'
    state: open
  - id: ac-2
    text: 'The same command without `--diagnose` prints no warning.'
    state: open
  - id: ac-3
    text: '`fmql subgraph` with `--follow` given twice returns the edges of both fields in one result.'
    state: open
  - id: ac-4
    text: 'A backend that fails as it starts shows in `fmql list-backends --format json` as not loaded, with its error.'
    state: open
  - id: ac-5
    text: 'The text output shows the same backend as unloadable, with its error and where it comes from.'
    state: open
  - id: ac-6
    text: 'With `FMQL_DEBUG` set, a failing `fmql index` or `fmql search` raises its error instead of printing it.'
    state: open
  - id: ac-7
    text: 'Without it, they print the error and exit with code 2.'
    state: open
  - id: ac-8
    text: '`fmql query` behaves the same with or without `FMQL_DEBUG`.'
    state: open
  - id: ac-9
    text: 'Only test files change.'
    state: open
---

# Test fmql update --diagnose, subgraph with several --follow, an unloadable backend and FMQL_DEBUG

## Goal

Four smaller behaviours of the `fmql` command have no test. Pin each as it is today.
