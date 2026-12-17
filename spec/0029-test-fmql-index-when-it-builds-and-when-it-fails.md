---
$schema: wanda-ide/spec/1
id: '0029'
title: 'Test fmql index, when it builds and when it fails'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests, cli]
batch: cli
ac:
  - id: ac-1
    text: 'With a fake index backend, a test finds that `fmql index` asks for the default location only when there is no `--out`, then reads the location, then builds.'
    state: open
  - id: ac-2
    text: 'The backend gets the documents that `--filter` picks, or all of them, sorted by id.'
    state: open
  - id: ac-3
    text: '`--field`, `--force` and `--option` reach the backend as its options.'
    state: open
  - id: ac-4
    text: 'The text output gives the counts, the time taken and the location, and `--format json` gives the same fields as JSON.'
    state: open
  - id: ac-5
    text: '`fmql index` with no `--out`, on a backend that has no default location, exits with code 2 and says to pass `--out`.'
    state: open
  - id: ac-6
    text: 'A backend that refuses the location, or fails to build, makes `fmql index` exit with code 2 and print its error.'
    state: open
  - id: ac-7
    text: 'Only test files change.'
    state: open
---

# Test fmql index, when it builds and when it fails

## Goal

Only an unknown backend and a scan backend are tested on `fmql index`. Pin a successful build, with its options and both outputs, and the other errors.

## Notes

A fake backend that reports a fixed time keeps the output free of the clock. When `--option fields=...` and `--field` are both given, the option wins; pin it as it is.
