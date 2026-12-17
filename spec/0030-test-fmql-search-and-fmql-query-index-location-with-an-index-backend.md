---
$schema: wanda-ide/spec/1
id: '0030'
title: 'Test fmql search and fmql query --index-location with an index backend'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests, cli]
batch: cli
ac:
  - id: ac-1
    text: '`fmql search --index LOC` passes that location and the `-k` value to the backend.'
    state: open
  - id: ac-2
    text: 'With only `-w`, `fmql search` uses the backend''s default location for that workspace.'
    state: open
  - id: ac-3
    text: 'With neither, `fmql search` exits with code 2 and says to pass `--index` or `--workspace`.'
    state: open
  - id: ac-4
    text: 'The `paths`, `rows` and `json` outputs show the hits the backend returns.'
    state: open
  - id: ac-5
    text: 'A test runs `fmql query` with `--search`, `--index` and `--index-location LOC`, and finds that the backend got `LOC`.'
    state: open
  - id: ac-6
    text: 'Only test files change.'
    state: open
---

# Test fmql search and fmql query --index-location with an index backend

## Goal

`fmql search` is tested only with the grep backend, which needs no index, and `fmql query --index-location` not at all. Pin how both use an index backend.
