---
$schema: wanda-ide/spec/1
id: '0028'
title: 'Let a quoted string in a Cypher query hold a keyword'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, cypher]
batch: cypher
ac:
  - id: ac-1
    text: '`MATCH (n) WHERE n.title = "CALL me" RETURN n` runs and returns the documents titled `CALL me`.'
    state: open
  - id: ac-2
    text: 'A quoted string that holds `WITH`, `UNION` or `min(` no longer gets a query refused.'
    state: open
  - id: ac-3
    text: 'A query that uses an unsupported construct outside a quoted string is still refused, with the same message.'
    state: open
  - id: ac-4
    text: 'Tests cover each of these cases.'
    state: open
---

# Let a quoted string in a Cypher query hold a keyword

## Goal

fmql looks for unsupported Cypher keywords in the raw query text, so it also finds them inside quoted strings and refuses a valid query. Look for them outside strings only.
