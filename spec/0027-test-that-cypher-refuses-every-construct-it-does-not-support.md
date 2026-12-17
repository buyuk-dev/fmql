---
$schema: wanda-ide/spec/1
id: '0027'
title: 'Test that Cypher refuses every construct it does not support'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests]
batch: cypher
ac:
  - id: ac-1
    text: 'For each of `allShortestPaths`, `UNION`, `CALL`, `min(`, `max(` and `collect(`, a test finds that a query using it is refused with a message naming it.'
    state: open
  - id: ac-2
    text: 'Only test files change.'
    state: open
---

# Test that Cypher refuses every construct it does not support

## Goal

Most unsupported Cypher constructs have a test that they are refused, but six do not. Add them.
