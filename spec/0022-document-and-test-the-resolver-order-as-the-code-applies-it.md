---
$schema: wanda-ide/spec/1
id: '0022'
title: 'Document and test the resolver order as the code applies it'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: ['0008']
tags: [onboarding, tests, docs]
ac:
  - id: ac-1
    text: 'A library test finds that a MATCH relation on a field returns the pairs from the resolver WORKSPACE.md sets for that field, not from the workspace''s default resolver.'
    state: done
  - id: ac-2
    text: 'A CLI test finds that `fmql query` with `--resolver` returns the pairs from the resolver WORKSPACE.md sets for the field, not from the one `--resolver` names.'
    state: done
  - id: ac-3
    text: 'A CLI test finds that `fmql update --dry-run` with `--resolver` shows a change to the document the WORKSPACE.md resolver picks, and writes nothing.'
    state: done
  - id: ac-4
    text: 'Each of these tests fails if `--resolver` or the default resolver wins over WORKSPACE.md.'
    state: done
  - id: ac-5
    text: 'The README gives the resolver order: a resolver given for the call, then the field''s binding in WORKSPACE.md, then the default resolver, then `path`.'
    state: done
  - id: ac-6
    text: 'The README says that `--resolver` sets the default resolver on `fmql query` and `fmql update`, so a field''s binding in WORKSPACE.md wins over it.'
    state: done
  - id: ac-7
    text: 'The README says that `--resolver` is the resolver for the call with `--follow` and on `fmql subgraph`, so it wins there.'
    state: done
  - id: ac-8
    text: 'Only test files and the README change.'
    state: done
runs:
  - 20261218T004005Z-0022-document-and-test-the-resolver-order-as-the-code-applies-it
---

# Document and test the resolver order as the code applies it

## Goal

In a MATCH relation, a field's resolver in WORKSPACE.md wins over `--resolver`. The README says `--resolver` always wins, and no test checks either. Make the README say what the code does, and pin it with tests.

## Notes

With `--follow` on `fmql query`, `--resolver` is also the resolver for the call, which wins; a test covers that case already.

## Decisions

- [x] The code's order stands: `--resolver` sets a default, and a field's own binding in WORKSPACE.md is more specific, so it wins.

## Report

- ac-1: Added `test_exec_relation_uses_field_binding_over_default_resolver` in `packages/fmql/tests/test_cypher.py`, on a workspace (new fixture `write_parent_bound_ws` in `tests/conftest.py`) whose WORKSPACE.md binds `parent` to `uuid` and where `parent: shared` finds a.md through `uuid`, c.md through `slug`. With a `slug` default, set in WORKSPACE.md (`default_resolver: slug`) and as `Workspace(default_resolver=SlugResolver())`, `MATCH (a)-[:parent]->(b)` returns only (b.md, a.md). `uv run pytest` on it: 2 passed.
- ac-2: Added `test_cypher_relation_uses_workspace_md_binding_over_resolver_flag` in `packages/fmql/tests/cli/test_query_cmd_cypher.py`: `fmql query 'MATCH (a)-[:parent]->(b) RETURN a, b' --resolver slug` prints only `b.md<TAB>a.md` (the `uuid` pair), not the `slug` pair (b.md, c.md). Passed.
- ac-3: Added `test_update_relation_uses_workspace_md_binding_over_resolver_flag` in `packages/fmql/tests/cli/test_update_cmd.py`: `fmql update 'MATCH (b)-[:parent]->(a) SET a.seen = true' --resolver slug --dry-run` shows `+++ b/a.md` with `+seen: true`, nothing for c.md, `1 changed` on stderr, and every .md file reads the same before and after. Passed.
- ac-4: Ran the four new test cases against two temporary mutations of the code, reverted with `git checkout` (with `PYTHONDONTWRITEBYTECODE=1` and the `__pycache__` folders cleared, so no stale bytecode ran). (1) The default resolver wins: `_reachable` in `cypher/executor.py` takes `workspace.default_resolver or workspace.resolvers.get(rel.field)`: all 4 failed, each getting (b.md, c.md). (2) `--resolver` wins: `Workspace` drops the WORKSPACE.md bindings when given a `default_resolver`: the CLI query test, the CLI update test and the kwarg case of the library test failed. The WORKSPACE.md-default case has no flag or kwarg, so it passed, and mutation (1) covers it. On the code as it is, all 4 passed.
- ac-5: `packages/fmql/README.md` (the root README.md links to it) has a new `#### Resolver order` section under `### Workspace configuration (WORKSPACE.md)`. It lists the order: 1. a resolver given for the call, 2. the field's binding in WORKSPACE.md, 3. the default resolver, 4. `path`. It replaces the old `Precedence:` line, which said `--resolver` always wins.
- ac-6: The README's new `Resolver order` section, the `--resolver` entry under Common flags, and the sentence after the resolver list under `## Traversal & resolvers` each say that `--resolver` sets the default resolver on `fmql query` and `fmql update`, so a field's binding in WORKSPACE.md wins over it in a `MATCH` relation.
- ac-7: The README's `Resolver order` section (item 1 and the paragraph after the list) and the `--resolver` entry under Common flags say that `--resolver` is the resolver for the call with `--follow` and on `fmql subgraph`, so it wins there. I checked this against `cmd_query.py` (`follow_resolver`), `cmd_subgraph.py` (`resolver=r`), `traversal.follow` and `subgraph.collect_subgraph`, which all use `resolver or workspace.resolvers.get(field) or workspace.default_resolver`. I also corrected the README's `resolve(v)` row, which claimed a per-field binding applies there: `cypher/expr.py` uses only the default resolver.
- ac-8: `git status --short` lists only `packages/fmql/README.md`, the test files `packages/fmql/tests/conftest.py`, `tests/test_cypher.py`, `tests/cli/test_query_cmd_cypher.py` and `tests/cli/test_update_cmd.py`, and this task file. No source file changed, and `make format` (black) left everything else unchanged.
