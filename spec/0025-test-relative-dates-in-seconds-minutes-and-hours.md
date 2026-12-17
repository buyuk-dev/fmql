---
$schema: wanda-ide/spec/1
id: '0025'
title: 'Test relative dates in seconds, minutes and hours'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests]
batch: query
ac:
  - id: ac-1
    text: 'With the clock frozen, a test resolves `now+30s`, `now-5m`, `now+2h` and `now-1d` to the frozen time moved by that much.'
    state: open
  - id: ac-2
    text: 'With the clock frozen, a test resolves `today+1h` to one hour after midnight UTC of the local date.'
    state: open
  - id: ac-3
    text: 'No test reads the real clock.'
    state: open
  - id: ac-4
    text: 'Only test files change.'
    state: open
---

# Test relative dates in seconds, minutes and hours

## Goal

Relative dates are tested only in days and weeks from today. Pin the other units, and dates relative to now.

## Notes

`today+1h` landing on midnight UTC of the local date may be a bug. Pin it as it is, and say so in a comment in the test.
