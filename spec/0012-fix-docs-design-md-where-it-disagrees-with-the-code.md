---
$schema: wanda-ide/spec/1
id: '0012'
title: 'Fix docs/design.md where it disagrees with the code'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
batch: core-docs
ac:
  - id: ac-1
    text: 'The CLI examples in docs/design.md use a full Cypher query and `-w`, such as `fmql query ''MATCH (t) WHERE t.status = "active" RETURN t'' -w ./project`.'
    state: done
  - id: ac-2
    text: 'The bulk `fmql update` example uses `today+0d`, not `today()`.'
    state: done
  - id: ac-3
    text: 'Every `fmql` command in docs/design.md runs.'
    state: done
  - id: ac-4
    text: 'No example in docs/design.md uses a `File` class.'
    state: done
  - id: ac-5
    text: 'docs/design.md shows a one-file edit the way fmql does it: with `fmql update` on that file''s path, or by parsing and writing the file in Python.'
    state: done
  - id: ac-6
    text: 'docs/design.md says that `.set()`, `.append()` and `.remove()` return a plan that writes nothing until it is applied.'
    state: done
  - id: ac-7
    text: 'Its Python edit examples apply the plan.'
    state: done
  - id: ac-8
    text: 'Its date comparisons call `today()` rather than pass the function.'
    state: done
  - id: ac-9
    text: 'docs/design.md says that a search backend is a scan or an indexed backend, found through the `fmql.search_index` entry points, and that fmql ships the `grep` backend.'
    state: done
  - id: ac-10
    text: 'docs/design.md no longer describes a single `search` function that returns ids.'
    state: done
  - id: ac-11
    text: 'docs/design.md names no `fmql[semantic]` or `fmql[sqlite]` extra.'
    state: done
  - id: ac-12
    text: 'docs/design.md says that semantic search is the separate `fmql-semantic` package.'
    state: done
  - id: ac-13
    text: 'The status in docs/design.md says that the design is built and released.'
    state: done
  - id: ac-14
    text: 'Only docs/design.md changes.'
    state: done
runs:
  - 20261217T235655Z-batch-core-docs-0008
---

# Fix docs/design.md where it disagrees with the code

## Goal

docs/design.md still reads as a plan, and its examples, edit model, search API and package extras differ from what fmql became. Fix it.

## Report

- ac-1: The CLI examples are now `fmql query 'MATCH (t) WHERE t.status = "active" AND t.priority > 2 RETURN t' -w ./project`, the same shape with `--follow blocked_by --depth 3`, and `fmql describe -w ./project`; the old positional forms fail with exit 2 ("unexpected extra argument"), the new ones exit 0 on a temp workspace.
- ac-2: The bulk update reads `... AND t.due_date < today+0d SET t.status = "escalated"`; with `today()` it fails with a cypher parse error (exit 2), with `today+0d` and `--dry-run` it shows the 2 overdue tasks escalated.
- ac-3: All 10 `fmql` commands were pulled from the doc as written and run with `uv run` from the worktree root on a temp workspace with the fields they use: 2 `query`, `describe`, 3 single-file `update`, 3 bulk `update` and the Close-a-task `update` all exited 0 (the `update` ones with `--yes` added, since with no terminal the confirm prompt stops them with "use --yes").
- ac-4: The `from fmql import File` example is gone; `grep -nE '\bFile\b' docs/design.md` finds nothing.
- ac-5: The single-file example now parses the file with `parse_file`, edits `packet.frontmatter` and writes it back with `serialize(packet)`, and its lead-in says that from the shell you run `fmql update` on the file's path, as the CLI examples do (`WHERE t.path = "tasks/task-42.md"`); run on a temp workspace, all six edits landed and an inline YAML comment was kept.
- ac-6: The bulk section now says `.set()`, `.append()` and `.remove()` (like `.rename()` and `.toggle()`) return an `EditPlan` that writes nothing until it is applied, with `plan.preview()` and `plan.apply()`, as query.py and edits.py define them.
- ac-7: Every Python edit, in the bulk block and in the daily-edit bullets, ends in `.apply(confirm=False)` or `plan.apply(confirm=False)`, and the doc says `apply()` asks for confirmation and `confirm=False` skips it; run on a temp workspace each wrote its files with no errors.
- ac-8: Both date comparisons are now `due_date__lt=today()`, with `from fmql import today` (exported in fmql/__init__.py); both ran and matched the 2 overdue tasks.
- ac-9: The search bullet now says a backend is a scan or an indexed backend, found through the `fmql.search_index` entry points, and that fmql ships the `grep` backend, as search/protocol.py, search/registry.py, the pyproject entry points and `fmql list-backends` show.
- ac-10: The `search(query: str) -> Iterable[PacketId]` protocol text is gone; a grep for `Iterable[PacketId]` finds nothing.
- ac-11: The `fmql[semantic]`, `fmql[sqlite]` extras line is replaced; a grep for `fmql\[` finds nothing.
- ac-12: The search bullet, Package Shape (`pip install fmql-semantic` adds the `semantic` backend) and Status say semantic search is the separate `fmql-semantic` package.
- ac-13: The Status, which said "Design phase", now says "Built and released": `fmql` on PyPI and semantic search in `fmql-semantic`, resting on the `core-v*` and `semantic-v*` tags and their tag-triggered publish workflows.
- ac-14: This task's edit touches docs/design.md alone (40 insertions, 28 deletions); checked with `git status --short` that every other changed file belongs to another task of the batch or is a task file.
