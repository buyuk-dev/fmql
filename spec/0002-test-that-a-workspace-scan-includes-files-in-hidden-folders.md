---
$schema: wanda-ide/spec/1
id: '0002'
title: 'Test that a workspace scan includes files in hidden folders'
status: todo
priority: 2
created: 2026-12-15
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests]
batch: workspace
ac:
  - id: ac-1
    text: 'A test builds a workspace with a file inside a hidden folder, such as `.x/y.md`, and finds that file among its documents.'
    state: open
  - id: ac-2
    text: 'A query over all documents of that workspace lists the file in the hidden folder.'
    state: open
  - id: ac-3
    text: 'The test fails if the scan skips hidden folders.'
    state: open
  - id: ac-4
    text: 'Only test files change.'
    state: open
---

# Test that a workspace scan includes files in hidden folders

## Goal

A workspace scan reads files in hidden folders today, and no test checks it. Pin it, so a later change cannot drop them unnoticed.
