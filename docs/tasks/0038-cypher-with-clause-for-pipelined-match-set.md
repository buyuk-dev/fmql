---
id: 0038
title: Cypher `WITH` clause — pipelined match-rank-limit-update in one query
status: open
priority: 2
created: 2026-05-17
updated: 2026-05-17
tags: [cypher, parser, executor, ergonomics]
depends_on: []
phase: cypher
---

## Goal

Standard Cypher uses `WITH` as an intermediate-result barrier: it takes whatever's flowed through it, lets you apply `ORDER BY` / `LIMIT` / `WHERE` on the projected set, and pipes only the surviving rows forward to subsequent clauses. `SET` after a `WITH` only writes to those forwarded rows.

FMQL's current grammar is flat: `MATCH ... [WHERE ...] [SET|REMOVE ...] [RETURN ...] [ORDER BY ...] [LIMIT N]`. `ORDER BY` and `LIMIT` apply to RETURN output only — `SET`/`REMOVE` writes still hit every binding matched by `MATCH+WHERE`, regardless of `LIMIT`. The README explicitly calls this out: "LIMIT 0 returns no rows; SET/REMOVE writes still apply to all matched bindings."

This blocks the canonical "pick top N and update only those" pattern, which shows up in:
- Sprint planning (pick top-N highest-priority backlog items, assign sprint)
- Prioritized archival (find oldest N done items, set archived flag)
- Top-N reassignment (pick top N by some criterion, set new owner)

The current workaround forces a two-step pipeline (read candidates, then update by id list), which leaks the limit semantics into the caller and rules out single-query workspace named-queries for these patterns.

## Acceptance criteria

- [ ] Cypher parser accepts `WITH` clauses between `MATCH` and subsequent `MATCH`/`SET`/`REMOVE`/`RETURN` clauses.
- [ ] `WITH var [, var]* [WHERE …] [ORDER BY …] [LIMIT N]` supported — at minimum projecting forward existing bindings, with optional WHERE/ORDER BY/LIMIT applied to the projected set.
- [ ] `SET`/`REMOVE` clauses after `WITH ... LIMIT N` apply only to the N forwarded bindings, not the original `MATCH` result.
- [ ] `RETURN` after `WITH` returns only the forwarded bindings.
- [ ] Multiple `WITH` chains supported (`MATCH ... WITH ... WITH ... SET ...`).
- [ ] Documentation: README section on `WITH`, examples for the common patterns (rank-and-limit-update).
- [ ] Tests covering: bare projection, WITH+WHERE, WITH+ORDER BY+LIMIT, SET/REMOVE after WITH+LIMIT writes only the limited subset, chained WITH, RETURN after WITH.

## Notes

This is real Cypher (Neo4j-compatible). Implementing it brings FMQL closer to the spec and unlocks a pattern that currently requires external orchestration.

Likely interacts with the executor's plan structure — WITH is a pipeline barrier that may require splitting the plan into stages. The current flat-grammar executor probably can't just bolt this on without restructuring the plan to support intermediate result sets.

Surfaced by task 0005 in `wandaos/templates` (scrum workspace template) when trying to write a single-query `plan_sprint` query that picks top-N by priority and assigns sprint. Without `WITH`, sprint planning has to be a two-step workflow.

Related: task 0039 (parameter binding + IN-list) — together they unlock both single-query rank-and-update and external-id-driven update.
