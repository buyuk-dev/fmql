---
$schema: wanda-ide/spec/1
id: '0031'
title: 'Test how fmql reads --option values'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests, cli]
batch: cli
ac:
  - id: ac-1
    text: 'A quoted value becomes text, `true` and `FALSE` become true and false, and `null` and `none` become empty.'
    state: open
  - id: ac-2
    text: '`42`, `-3` and `1.5` become numbers, and `2024-01-31` becomes a date.'
    state: open
  - id: ac-3
    text: 'Any other value stays text.'
    state: open
  - id: ac-4
    text: '`--option =v` fails and says the key is empty.'
    state: open
  - id: ac-5
    text: 'Only test files change.'
    state: open
---

# Test how fmql reads --option values

## Goal

Only one `--option` value is tested. Pin how each kind of value is read.
