---
$schema: wanda-ide/spec/1
id: '0012'
title: 'Fix docs/design.md where it disagrees with the code'
status: todo
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
batch: core-docs
ac:
  - id: ac-1
    text: 'The CLI examples in docs/design.md use a full Cypher query and `-w`, such as `fmql query ''MATCH (t) WHERE t.status = "active" RETURN t'' -w ./project`.'
    state: open
  - id: ac-2
    text: 'The bulk `fmql update` example uses `today+0d`, not `today()`.'
    state: open
  - id: ac-3
    text: 'Every `fmql` command in docs/design.md runs.'
    state: open
  - id: ac-4
    text: 'No example in docs/design.md uses a `File` class.'
    state: open
  - id: ac-5
    text: 'docs/design.md shows a one-file edit the way fmql does it: with `fmql update` on that file''s path, or by parsing and writing the file in Python.'
    state: open
  - id: ac-6
    text: 'docs/design.md says that `.set()`, `.append()` and `.remove()` return a plan that writes nothing until it is applied.'
    state: open
  - id: ac-7
    text: 'Its Python edit examples apply the plan.'
    state: open
  - id: ac-8
    text: 'Its date comparisons call `today()` rather than pass the function.'
    state: open
  - id: ac-9
    text: 'docs/design.md says that a search backend is a scan or an indexed backend, found through the `fmql.search_index` entry points, and that fmql ships the `grep` backend.'
    state: open
  - id: ac-10
    text: 'docs/design.md no longer describes a single `search` function that returns ids.'
    state: open
  - id: ac-11
    text: 'docs/design.md names no `fmql[semantic]` or `fmql[sqlite]` extra.'
    state: open
  - id: ac-12
    text: 'docs/design.md says that semantic search is the separate `fmql-semantic` package.'
    state: open
  - id: ac-13
    text: 'The status in docs/design.md says that the design is built and released.'
    state: open
  - id: ac-14
    text: 'Only docs/design.md changes.'
    state: open
---

# Fix docs/design.md where it disagrees with the code

## Goal

docs/design.md still reads as a plan, and its examples, edit model, search API and package extras differ from what fmql became. Fix it.
