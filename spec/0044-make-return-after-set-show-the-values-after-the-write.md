---
$schema: wanda-ide/spec/1
id: '0044'
title: 'Make RETURN after SET show the values after the write'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, cypher]
ac:
  - id: ac-1
    text: 'In a query that sets fields and returns them, such as `SET t.status = "archived" RETURN t.status`, the returned values are the ones after the write.'
    state: done
  - id: ac-2
    text: '`RETURN t` and `RETURN t.field` in such a query agree.'
    state: done
  - id: ac-3
    text: 'A dry run returns the values the write would give.'
    state: done
  - id: ac-4
    text: 'The test that expects the values from before the write is changed to expect the ones after it.'
    state: done
runs:
  - 20261218T004005Z-0044-make-return-after-set-show-the-values-after-the-write
---

# Make RETURN after SET show the values after the write

## Goal

After a SET, `RETURN t.status` shows the value from before the write, while `RETURN t` shows the document after it. The README promises the values after the write, as Neo4j does. Make the code keep that promise.

## Decisions

- [x] The code follows the README and Neo4j, so both RETURN shapes show the values after the write.

## Report

- ac-1: `compile_cypher_ast` now projects RETURN fields and ORDER BY against `EditPlan.edited_frontmatter()` (new, in `edits.py`), the frontmatter in memory after the write; see ADR 0032. Tests `test_set_with_return_shows_values_after_the_write`, `test_remove_with_return_shows_the_field_gone`, `test_set_with_return_orders_by_the_values_after_the_write` (tests/test_cypher_set.py) and CLI `test_cypher_set_return_field_shows_the_value_after_the_write` fail on the old source and pass now.
- ac-2: `fmql query --format json` for `RETURN t` takes frontmatter from `CypherExecution.frontmatter` (cmd_query.py). `test_cypher_set_return_var_and_field_agree` and `test_set_with_return_matches_the_frontmatter_the_write_gives` check that both shapes and the written files agree.
- ac-3: The values come from the plan, not from the files, so a dry run returns them too: `test_cypher_set_return_dry_run_shows_the_values_the_write_gives` (also checks the file is untouched) and the dry-run case in the agree test.
- ac-4: `test_set_with_return_runs_both`, which only noted "Pre-apply" and checked packet ids, is replaced by `test_set_with_return_shows_values_after_the_write`, which expects the values after the write. The new tests were run on the old source (7 failed) and on the new (all pass).
