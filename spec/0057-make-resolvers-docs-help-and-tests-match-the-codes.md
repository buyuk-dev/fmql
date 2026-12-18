---
$schema: wanda-ide/spec/2
id: 57
title: Make --resolver's docs, help and tests match the code's precedence
status: done
priority: 3
tags:
  - tech-debt
from: 0022-document-and-test-the-resolver-order-as-the-code-applies-it
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "README implies --resolver reaches MATCH relations on subgraph (packages/fmql/README.md:436). What is wrong: The new Resolver order text (and the Common flags entry at line 144) says that on `fmql subgraph`, `--resolver` is the resolver for the call and wins over a field's binding. In fact `cmd_subgraph.py` builds the Workspace without `default_resolver`, so the flag never reaches a `MATCH` relation in subgraph's query. On a workspace with no bindings, `fmql query 'MATCH (a)-[:parent]->(b) RETURN a, b' --resolver slug` returns `b.md c.md`, but `fmql subgraph 'MATCH (a)-[:parent]->(b) RETURN b' --resolver slug --follow parent` seeds nothing. Why it matters: The task exists to make the README say what the code does. A reader would expect `--resolver` to apply to subgraph's own MATCH as it does on `fmql query`, and would get empty seeds without an error. What to do: The README says that on `fmql subgraph`, `--resolver` applies only to the walk of the `--follow` fields. A `MATCH` relation in its query goes by the field's binding, then `fmql.default_resolver`, then `path`, and never by `--resolver`."
    state: done
  - id: ac-2
    text: "No test pins subgraph --resolver over a WORKSPACE.md binding (packages/fmql/tests/cli/test_subgraph_cmd.py). What is wrong: The README now states that `--resolver` on `fmql subgraph` wins over a field's binding in `WORKSPACE.md`. No test in `test_subgraph_cmd.py` or `test_subgraph.py` uses a workspace with a binding, so nothing checks that claim. Only the `--follow` case on `fmql query` is covered (`test_query_cli_resolver_overrides_workspace_md_binding`). Why it matters: The task's goal is to document the resolver order and pin it with tests. If the order in `subgraph.py` (`resolver or workspace.resolvers.get(field) or default`) changed, the README would turn wrong and no test would fail. What to do: A CLI test runs `fmql subgraph ... --follow parent --resolver slug` on a workspace whose `WORKSPACE.md` binds `parent` to another resolver (the `write_parent_bound_ws` fixture fits). It checks that the edges come from `slug`, and it fails if the binding wins."
    state: done
  - id: ac-3
    text: "CLI help and skill misstate what --resolver does (packages/fmql/src/fmql/cli/cmd_query.py:94). What is wrong: The `--resolver` help on `fmql query` (cmd_query.py:94) and `fmql update` (cmd_update.py:33) says it is the default resolver \"applied to every relationship\". In a MATCH relation a field's binding in WORKSPACE.md wins over it, and with `--follow` it is the call's resolver instead. The skill (skills/fmql/SKILL.md:66) says to pass a resolver with `--resolver` or set it in WORKSPACE.md, but not that a binding wins. This is separate from the missing `key` in debt 0052 ac-1. Why it matters: The README now documents the real order, but `--help` and the agent skill still say the old thing. Users and agents who pass `--resolver` for a bound field get the binding's results with no warning. What to do: The `--resolver` help on `query` and `update` says a field's WORKSPACE.md binding wins over it in a MATCH relation, and SKILL.md states the same order the README gives."
    state: done
description: The README says --resolver reaches subgraph's MATCH relations, which it does not, and no test pins its override of a WORKSPACE.md binding. Readers get empty seeds without an error.
batch: debt-core
runs:
  - 20261218T193304Z-batch-debt-core-0052
---

# Make --resolver's docs, help and tests match the code's precedence

## Goal

Pay off the tech debt the review of 0022-document-and-test-the-resolver-order-as-the-code-applies-it left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-2 of `reviews/0022.md`; the reviewer answered yes to: introduced, own-code.
- ac-2: review-3 of `reviews/0022.md`; the reviewer answered yes to: introduced.
- ac-3: review-4 of `reviews/0022.md`; the reviewer answered yes to: none.
- Filed by the harness, when the task landed.

## Report

- ac-1: README Resolver order, the Common flags entry and the `--resolver` help of `fmql subgraph` now say that on `fmql subgraph` `--resolver` applies only to the walk of the `--follow` fields; a `MATCH` relation in its query goes by the field's binding, then `fmql.default_resolver`, then `path`, and never by `--resolver`. Pinned by new `tests/cli/test_subgraph_cmd.py::test_subgraph_resolver_does_not_reach_a_match_relation`: with `parent` bound to `uuid` and `--resolver slug`, `MATCH (b)-[:parent]->(p) RETURN p` seeds `a.md`, the uuid target. Passes.
- ac-2: New `tests/cli/test_subgraph_cmd.py::test_subgraph_resolver_wins_over_workspace_md_binding_in_the_walk` runs `fmql subgraph ... --follow parent --resolver slug` on `write_parent_bound_ws` (`parent: uuid`) and asserts the edge `b.md -> c.md` (slug). Passes. With the order in `subgraph.py` swapped so that the binding wins, it fails (`target 'a.md' != 'c.md'`); checked, then restored.
- ac-3: The `--resolver` help of `fmql query` says it is the default in a MATCH relation, so a field's WORKSPACE.md binding wins over it, and that with `--follow` it resolves the walk; `fmql update` says a field's binding wins over it. SKILL.md gives the README's order: walk resolver, binding, default (`--resolver`, else `default_resolver`), `path`. Tests: `tests/cli/test_resolver_option.py::test_resolver_help_says_a_binding_wins_in_a_match_relation` and `test_subgraph_resolver_help_says_it_resolves_only_the_walk`, plus `tests/test_skill.py` (all pass).
