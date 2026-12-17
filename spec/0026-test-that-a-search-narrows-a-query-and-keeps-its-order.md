---
$schema: wanda-ide/spec/1
id: '0026'
title: 'Test that a search narrows a query and keeps its order'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests]
batch: query
ac:
  - id: ac-1
    text: 'A query with a search passes the location it is given to the search index, and does not ask for the default one.'
    state: open
  - id: ac-2
    text: 'A search asks the index for as many hits as the workspace has documents, and for one on an empty workspace.'
    state: open
  - id: ac-3
    text: 'Hits that come back out of order, with different scores, are returned in document order.'
    state: open
  - id: ac-4
    text: 'A hit that names no document in the workspace is dropped.'
    state: open
  - id: ac-5
    text: 'Only test files change.'
    state: open
---

# Test that a search narrows a query and keeps its order

## Goal

A search narrows the documents a query returns, and keeps their order. Only the default location is tested. Pin the rest of how a query uses a search.
