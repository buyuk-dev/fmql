---
id: 0039
title: Cypher `$param` parameter binding + `IN $list` + CLI `--param` flag
status: open
priority: 2
created: 2026-05-17
updated: 2026-05-17
tags: [cypher, parser, executor, cli, ergonomics]
depends_on: []
phase: cypher
---

## Goal

Currently FMQL queries inline all values as Cypher literals. Callers that want to pass values from outside (a prior query's output, an import, user selection, an agent's result) have to assemble the query string by hand, deal with quoting, and risk injection-style breakage. Standard Cypher supports `$name` parameter placeholders that the parser leaves as parameter slots and the executor binds at run time with typed values.

The most painful current gap is `WHERE x IN $list` where `$list` is supplied by the caller. With a literal list (`IN ["a", "b", "c"]`) it works, but constructing that literal string from external data is the caller's problem. Proper parameter binding makes this clean.

Use cases:
- Workspace named queries with parameters (`fmql query @assign_to_sprint --param ids='["0001","0002"]' --param sprint_id="2026-q2-s3"`).
- Piped workflows: `fmql query @candidates --capacity=10 | fmql query @assign_to_sprint --param ids=- --param sprint_id="..."`.
- Agent-driven updates where the agent computed a set of ids and wants to apply a SET to those specific ids.
- External tool imports (Jira export → ids → bulk update in workspace).

## Acceptance criteria

- [ ] Cypher parser accepts `$name` parameter placeholders in WHERE expressions, SET RHS, RETURN, ORDER BY.
- [ ] Executor binds `$name` to typed values supplied at run time (string, number, bool, list, dict).
- [ ] `IN $list` resolves correctly with list-typed parameters.
- [ ] CLI: `--param name=value` flag, repeatable. Value sources: inline literal (`--param name=value`), file (`--param name=@path/to/file`), stdin (`--param name=-`).
- [ ] List values parseable as JSON (`--param ids='["a","b","c"]'`) and from line-oriented files/stdin (one value per line).
- [ ] Type inference: JSON-parseable values parse as JSON; otherwise string. Caller can force string with explicit quoting.
- [ ] Clear errors on: missing required parameter, unused parameter, type mismatch (e.g. binding a string where the query uses it as a list).
- [ ] Documentation: README section on parameters, examples for the named-queries pattern and piped workflows.
- [ ] Tests: parameter binding in WHERE/SET/RETURN/ORDER BY, IN-list with list parameter, missing-param error, type-mismatch error, file/stdin source for list params.

## Notes

`$name` is the Neo4j-standard convention. Adopting it keeps FMQL queries portable to Neo4j drivers (the kwargs API already supports parameter binding through Python; this is the equivalent at the CLI / string-query level).

Surfaced by task 0005 in `wandaos/templates` (scrum workspace template) — sprint planning, ingest-id allocation, and any agent-produced-id update workflow needs this.

Related: task 0038 (`WITH` clause) addresses single-query rank-and-update; this task addresses external-id-driven updates. Together they cover the two ways "update a specific set of items" gets expressed.

Worth noting: workspace named queries (defined in `WORKSPACE.md` `fmql.queries:`) become significantly cleaner with proper parameter binding. The mustache-style `{name}` substitution is a string-paste pre-parse hack; `$name` is the post-parse, typed equivalent.
