---
$schema: wanda-ide/spec/1
id: '0038'
title: 'Print an error, not a traceback, for a missing semantic index'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, semantic]
batch: semantic
ac:
  - id: ac-1
    text: '`fmql search --backend semantic --index <missing file>` exits with code 2 and prints one `error:` line that names the missing file.'
    state: open
  - id: ac-2
    text: 'A test covers it.'
    state: open
---

# Print an error, not a traceback, for a missing semantic index

## Goal

A search on a missing semantic index ends in a traceback and exit code 1. Every other error of `fmql search` prints one line and exits with code 2. Do the same here.
