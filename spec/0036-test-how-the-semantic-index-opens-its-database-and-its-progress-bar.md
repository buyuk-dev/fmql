---
$schema: wanda-ide/spec/1
id: '0036'
title: 'Test how the semantic index opens its database, and its progress bar'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests, semantic]
batch: semantic
ac:
  - id: ac-1
    text: 'After a build, the index file is in WAL mode.'
    state: open
  - id: ac-2
    text: 'A connection that can write has `synchronous` set to NORMAL.'
    state: open
  - id: ac-3
    text: 'When sqlite-vec fails to load, a sparse-only query still returns hits and a hybrid query fails.'
    state: open
  - id: ac-4
    text: 'With no terminal, or nothing to embed, no progress bar shows.'
    state: open
  - id: ac-5
    text: 'With a terminal and tqdm installed, a bar shows, named for its task and counting documents.'
    state: open
  - id: ac-6
    text: 'With tqdm missing, no bar shows and nothing fails.'
    state: open
  - id: ac-7
    text: 'Only test files change.'
    state: open
---

# Test how the semantic index opens its database, and its progress bar

## Goal

No test checks how the semantic index sets up its database, that a sparse-only query needs no sqlite-vec, or when the progress bar shows. Pin them.
