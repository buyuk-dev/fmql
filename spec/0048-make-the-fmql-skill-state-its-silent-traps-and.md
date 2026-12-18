---
$schema: wanda-ide/spec/2
id: 48
title: Make the fmql skill state its silent traps and test its Python section
status: done
priority: 2
tags:
  - tech-debt
from: 0009-make-one-fmql-agent-skill-with-semantic-search-in-a-reference-file
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: 'Skill leaves out silent traps that --help does not cover (packages/fmql/skills/fmql/SKILL.md:103). What is wrong: Neither the old skill nor the new one says that: `<>` and `NOT IN` match files that lack the field; `+=` with a list value appends it as one nested element (`[a, [p, q]]`); the grep backend ignores case and has `case_sensitive` and `regex` --option keys; `t.id` reads the frontmatter `id`, while `_id` and `_path` always give the path; body wikilinks become `mentions` and `embeds` links; `fmql search` keeps 10 hits by default, so the pipe at line 109 edits at most 10 files; dense_only and sparse_only cannot be combined; api_base and api_key are also sent to the reranker. Why it matters: Each one gives a wrong or partial result without an error, which is the kind of knowledge the skill exists to hold. What to do: SKILL.md and semantic.md state each of these in a sentence where it applies.'
    state: done
  - id: ac-2
    text: "Skill test does not check the Python section (packages/fmql/tests/test_skill.py:28). What is wrong: The test reads only bash fences and inline fmql commands, so the Python example and the `where` op list at SKILL.md:143 are never checked; the list already leaves out `not`, an alias of `ne`. Why it matters: The task's goal is that nothing the skill shows can drift again, and the Python section can. What to do: The test runs the Python block against a small workspace and asserts that the op list equals the ops the filters module accepts."
    state: done
description: Each trap gives a wrong or partial result with no error. The skill test also skips the Python example, where the where-op list already omits `not`.
runs:
  - 20261218T004005Z-0048-make-the-fmql-skill-state-its-silent-traps-and
---

# Make the fmql skill state its silent traps and test its Python section

## Goal

Pay off the tech debt the review of 0009-make-one-fmql-agent-skill-with-semantic-search-in-a-reference-file left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-7 of `reviews/0009.md`; the reviewer answered yes to: own-code.
- ac-2: review-8 of `reviews/0009.md`; the reviewer answered yes to: own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: Checked each trap by running fmql on a scratch workspace (`<>`/`NOT IN` return files without the field, `+=` with a list gives `[a, [p, q]]`, `t.id` is empty without a frontmatter id while `_id`/`_path` give the path, body wikilinks and embeds give `mentions`/`embeds` edges, grep is case-insensitive) and by reading the code (`fmql-semantic` config rejects `dense_only`+`sparse_only`; its reranker call passes the embedding `api_base`/`api_key`; `fmql search -k` defaults to 10). Each is now one sentence in `packages/fmql/skills/fmql/SKILL.md` or `references/semantic.md`, where it applies.
- ac-2: `packages/fmql/tests/test_skill.py` gains `test_python_blocks_run_and_show_their_results` (runs the Python blocks against a small workspace and checks the result comment) and `test_where_op_list_is_the_ops_the_filters_module_accepts` (op list equals `fmql.filters._OPS`). SKILL.md's list now names `not`. The op-list test failed with `not` removed and passes with it; `pytest packages/fmql/tests/test_skill.py` passes.
