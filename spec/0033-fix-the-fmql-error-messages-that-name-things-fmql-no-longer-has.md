---
$schema: wanda-ide/spec/1
id: '0033'
title: 'Fix the fmql error messages that name things fmql no longer has'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, cli]
batch: cli
ac:
  - id: ac-1
    text: '`fmql update` with a query that has no SET or REMOVE says to use `fmql query` for read-only queries.'
    state: open
  - id: ac-2
    text: '`fmql update` with a query that has RETURN or ORDER BY says to use `fmql query` for projections.'
    state: open
  - id: ac-3
    text: 'An `--option` value that starts with `[` or `{` is refused with a message that says to quote it, and names no `:=`.'
    state: open
  - id: ac-4
    text: 'A test covers each of these messages.'
    state: open
---

# Fix the fmql error messages that name things fmql no longer has

## Goal

Two messages of `fmql update` name `fmql cypher`, which became part of `fmql query` in 0.3.0, and the `--option` error names a `:=` syntax that no option accepts. Fix all three.
