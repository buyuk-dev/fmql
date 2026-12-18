---
id: 0032
title: RETURN after SET or REMOVE projects the values the write gives
status: accepted
date: 2026-12-18
context_task: 0044
---

## Context

In `fmql query`, `RETURN t.status` after `SET t.status = "archived"` printed the value from before the write, because the executor projected the bindings before any edit. `RETURN t --format json` printed the frontmatter read from the workspace after the write, so the two shapes disagreed. In a dry run, nothing is written, so `RETURN t --format json` showed the old values too. The README promises the post-write state, as Neo4j does.

## Decision

- `EditPlan.edited_frontmatter()` returns the plain frontmatter each edited packet will have after the write, computed in memory by the same op code `compile()` uses. A packet whose edits error is left out, since it is not written.
- `compile_cypher_ast` calls it once, and projects `RETURN` fields and sorts `ORDER BY` against those values. `CypherExecution.frontmatter` carries them.
- `fmql query --format json` takes a packet's frontmatter from `CypherExecution.frontmatter` when it has it, else from the workspace.
- `WHERE` still matches on the values before the write, as in Neo4j.
- The values come from the plan, not from re-reading files after the write, so a dry run and a real run return the same rows, and apply and projection cannot drift apart.

## Consequences

- `RETURN t`, `RETURN t.field` and `ORDER BY` agree, applied or not.
- A packet whose write errors keeps its old values in the result.
- The plan's frontmatter is computed once more than before for a SET or REMOVE with RETURN (a deep copy per edited packet). A query without RETURN, such as `fmql update`, skips it, since nothing would read it.
