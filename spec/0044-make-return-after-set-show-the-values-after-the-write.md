---
$schema: wanda-ide/spec/1
id: '0044'
title: 'Make RETURN after SET show the values after the write'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, cypher]
ac:
  - id: ac-1
    text: 'In a query that sets fields and returns them, such as `SET t.status = "archived" RETURN t.status`, the returned values are the ones after the write.'
    state: open
  - id: ac-2
    text: '`RETURN t` and `RETURN t.field` in such a query agree.'
    state: open
  - id: ac-3
    text: 'A dry run returns the values the write would give.'
    state: open
  - id: ac-4
    text: 'The test that expects the values from before the write is changed to expect the ones after it.'
    state: open
---

# Make RETURN after SET show the values after the write

## Goal

After a SET, `RETURN t.status` shows the value from before the write, while `RETURN t` shows the document after it. The README promises the values after the write, as Neo4j does. Make the code keep that promise.

## Decisions

- [ ] The code follows the README and Neo4j, so both RETURN shapes show the values after the write.
