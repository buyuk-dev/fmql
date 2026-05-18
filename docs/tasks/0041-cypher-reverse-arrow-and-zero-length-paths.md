---
id: 0041
title: Cypher MATCH — reverse-arrow `<-` and zero-length paths (`*0..` includes origin)
status: open
priority: 3
created: 2026-05-17
updated: 2026-05-17
tags: [cypher, parser, executor]
depends_on: []
phase: cypher
---

## Goal

Two standard-Cypher behaviors in MATCH path patterns are missing in FMQL. Both surface when trying to express "find items that transitively depend on a blocked item, including the blocked items themselves" as a single Cypher query — currently impossible, forcing fallback to the CLI traversal layer (`--follow`, `--direction reverse`, `--include-origin`).

**1. Reverse arrow (`<-`).** The grammar only accepts `->`:

```
rel: "-" "[" ":" IDENT star_spec? "]" "->"
```

So `(a)<-[:rel]-(b)` doesn't parse. Standard Cypher allows both directions; the executor's `_neighbors` only walks `iter_forward_targets`, but adding reverse semantics is symmetrical (walk fields *pointing at* the node).

**2. Zero-length paths (`*0..`).** The grammar accepts `*0..` as valid syntax (`range_both` permits `lo == 0`), but the executor's `_reachable` never adds the origin to the result set. `per_depth` only accumulates `frontier` after hop increments past zero. Standard Cypher `*0..` matches paths of length zero (the start node itself) or more.

## Acceptance criteria

- [ ] Grammar accepts `<-[:field]-` and `-[:field]->` as the two valid rel shapes (optionally also `-[:field]-` undirected; not required).
- [ ] Executor walks reverse direction by collecting packets that reference the current node via the named field (inverse of `iter_forward_targets`).
- [ ] `*0..` (and explicit `*0..N`) includes the origin packet in the result set when min_hops is 0, in addition to packets reachable via 1+ hops.
- [ ] Documentation: README clarification on path-pattern direction support and `*0..` semantics; portability note removed if it called out the limitation.
- [ ] Tests covering: reverse-arrow parsing and execution, mixed-direction multi-hop patterns, `*0..` returns origin + transitively reachable, `*0..N` bounded zero-or-more.

## Notes

Surfaced by task 0005 in `wandaos/templates` (scrum workspace) — `blocked_items` query wants to return direct status=blocked items plus everything transitively dependent on them. The single-Cypher way to write this is `match (t)-[:depends_on*0..]->(b) where b.status = "blocked" return distinct t`, which depends on both features.

The CLI traversal layer already handles both (via `--direction reverse` and `--include-origin`), so the underlying graph mechanics are present — this task lifts them into the MATCH grammar+executor for in-query use.

Related: tasks 0038 (`WITH`), 0039 (parameter binding), 0040 (`fmql edit`) — all surfaced by writing real workspaces against the current Cypher surface.

Undirected (`-[:field]-`) is probably not worth implementing for v1 of this — frontmatter fields have inherent direction (the field is *on* one packet pointing *at* another), and "either direction" patterns can be expressed via the runtime layer if needed. Listed as optional in the criteria; skip unless asked.
